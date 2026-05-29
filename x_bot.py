"""X (Twitter) bid bot. Persistent browser context, UI-driven (no API)."""

import os
import random
import re
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, Page, TimeoutError as PWTimeout

from config import KEYWORDS, DAILY_LIMITS, DELAY_RANGE
from db import already_processed, mark_processed, count_today
from ai import generate_bid

PLATFORM = "x"
SEARCH_URL = "https://x.com/search?q={kw}&src=typed_query&f=live"
TWEET_ID_RE = re.compile(r"/status/(\d+)")


def human_delay(a=1.0, b=3.0):
    time.sleep(random.uniform(a, b))


def safe_goto(page: Page, url: str):
    for _ in range(3):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(4000)
            return True
        except Exception as e:
            print(f"[x] goto retry: {e}")
            time.sleep(2)
    return False


def process_tweet(page: Page, tweet) -> bool:
    try:
        link = tweet.locator('a[href*="/status/"]').first
        href = link.get_attribute("href") or ""

        m = TWEET_ID_RE.search(href)
        if not m:
            return False

        tid = m.group(1)

        if already_processed(tid, PLATFORM):
            return False

        text = (tweet.inner_text() or "").strip()
        if len(text) < 30:
            return False

        reply_btn = tweet.locator('button[data-testid="reply"]').first
        reply_btn.scroll_into_view_if_needed()
        human_delay(1, 2)

        reply_btn.click()
        human_delay(2, 4)

        bid = generate_bid(text[:1000])

        editor = page.locator('div[data-testid="tweetTextarea_0"]').first
        editor.wait_for(state="visible", timeout=10000)

        editor.click()
        page.wait_for_timeout(1000)

        # ✅ FIX: replace unstable typing
        editor.fill(bid)

        human_delay(1.5, 3)

        send = page.locator('button[data-testid="tweetButton"]').first
        send.wait_for(state="visible", timeout=10000)
        send.click()

        mark_processed(tid, PLATFORM, bid)
        print(f"[x] replied to {tid}")

        human_delay(2, 4)
        return True

    except PWTimeout:
        return False
    except Exception as e:
        print(f"[x] tweet error: {e}")
        return False


def run():
    if count_today(PLATFORM) >= DAILY_LIMITS[PLATFORM]:
        print("[x] daily cap reached")
        return

    data_dir = Path(os.getenv("BROWSER_DATA_DIR", "browser_data")) / PLATFORM
    delay_lo, delay_hi = DELAY_RANGE[PLATFORM]

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(data_dir),
            headless=False,
            viewport={"width": 1280, "height": 900},
            args=["--disable-blink-features=AutomationControlled"]
        )

        page = ctx.new_page()

        for kw in random.sample(KEYWORDS, len(KEYWORDS)):

            if page.is_closed():
                print("[x] page closed, exiting")
                break

            if count_today(PLATFORM) >= DAILY_LIMITS[PLATFORM]:
                break

            url = SEARCH_URL.format(kw=kw.replace(" ", "%20"))

            if not safe_goto(page, url):
                continue

            page.wait_for_timeout(3000)

            if not page.is_closed():
                page.mouse.wheel(0, 1500)

            human_delay(2, 4)

            tweets = page.locator('article[data-testid="tweet"]').all()

            for tweet in tweets[:4]:

                if page.is_closed():
                    break

                if count_today(PLATFORM) >= DAILY_LIMITS[PLATFORM]:
                    break

                process_tweet(page, tweet)
                time.sleep(random.uniform(delay_lo, delay_hi))

        ctx.close()


if __name__ == "__main__":
    run()