#!/usr/bin/env python3
"""
post_to_twitter.py — Playwright browser automation for Twitter thread posting
Logs in once, saves session, composes full thread in one shot, posts it.
Usage: python post_to_twitter.py [path/to/twitter_thread.md]
"""

import asyncio
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from dotenv import load_dotenv
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

load_dotenv()

COOKIES_FILE = Path(".twitter_session.json")
TWITTER_EMAIL    = os.getenv("TWITTER_EMAIL", os.getenv("PRIMARY_EMAIL", ""))
TWITTER_PASSWORD = os.getenv("PW_TWITTER", "")
TWITTER_HANDLE   = "freshgodd_life"


# ─────────────────────────────────────────
# PARSE THREAD FILE
# ─────────────────────────────────────────
def parse_thread(text: str) -> list:
    parts = re.split(r'\n(?=\d+\/)', text.strip())
    tweets = []
    for part in parts:
        t = re.sub(r'^\d+\/\s*', '', part.strip())
        if t:
            tweets.append(t[:280])
    return tweets


# ─────────────────────────────────────────
# SESSION MANAGEMENT
# ─────────────────────────────────────────
async def save_session(context):
    cookies = await context.cookies()
    COOKIES_FILE.write_text(json.dumps(cookies), encoding="utf-8")
    print("Session saved.")


async def load_session(context) -> bool:
    if not COOKIES_FILE.exists():
        return False
    try:
        cookies = json.loads(COOKIES_FILE.read_text(encoding="utf-8"))
        await context.add_cookies(cookies)
        return True
    except Exception:
        return False


# ─────────────────────────────────────────
# LOGIN
# ─────────────────────────────────────────
async def login(page):
    """Open Twitter login page and wait for the user to log in manually."""
    await page.goto("https://x.com/i/flow/login", wait_until="domcontentloaded")
    print("\n" + "="*55)
    print("  MANUAL LOGIN REQUIRED")
    print("  A browser window has opened.")
    print(f"  Log in as: {TWITTER_EMAIL}")
    print("  Once you are on your Twitter home feed,")
    print("  come back here and press ENTER to continue.")
    print("="*55 + "\n")
    input("  Press ENTER after you are fully logged in... ")
    await page.wait_for_timeout(1500)
    print(f"Continuing. Current URL: {page.url}")


# ─────────────────────────────────────────
# POST THREAD
# ─────────────────────────────────────────
async def post_thread(page, tweets: list):
    print(f"\nComposing {len(tweets)}-tweet thread...")

    # Open compose
    await page.goto("https://x.com/home", wait_until="domcontentloaded")
    await page.wait_for_timeout(2000)

    compose_btn = page.locator('[data-testid="SideNav_NewTweet_Button"]')
    await compose_btn.wait_for(state="visible", timeout=10000)
    await compose_btn.click()
    await page.wait_for_timeout(1500)

    for i, tweet_text in enumerate(tweets):
        print(f"  Writing tweet {i+1}/{len(tweets)}...")

        # Focus the correct textarea
        textarea = page.locator(f'[data-testid="tweetTextarea_{i}"]')
        await textarea.wait_for(state="visible", timeout=8000)
        await textarea.click()
        await page.wait_for_timeout(300)

        # Type the tweet (fill can sometimes miss; type is more reliable)
        await textarea.type(tweet_text, delay=15)
        await page.wait_for_timeout(500)

        # Add next slot unless this is the last tweet
        if i < len(tweets) - 1:
            add_btn = page.locator('[data-testid="addButton"]')
            await add_btn.wait_for(state="visible", timeout=5000)
            await add_btn.click()
            await page.wait_for_timeout(800)

    print("All tweets written. Posting thread...")

    # Post all
    post_btn = page.locator('[data-testid="tweetButtonInline"]')
    await post_btn.wait_for(state="visible", timeout=5000)
    await post_btn.click()
    await page.wait_for_timeout(4000)

    print(f"\nThread posted to @{TWITTER_HANDLE}!")


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────
async def main(thread_file: Path):
    text = thread_file.read_text(encoding="utf-8")
    tweets = parse_thread(text)

    if not tweets:
        print("ERROR: No tweets parsed. Check the thread file format (needs '1/ 2/ 3/' numbering).")
        return

    print(f"Thread file: {thread_file}")
    print(f"Tweets found: {len(tweets)}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=50)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 900},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = await context.new_page()

        # Try saved session
        session_loaded = await load_session(context)
        if session_loaded:
            print("Session found — checking if still valid...")
            await page.goto("https://x.com/home", wait_until="domcontentloaded")
            await page.wait_for_timeout(2500)
            if "login" in page.url or await page.locator('[data-testid="loginButton"]').is_visible():
                print("Session expired — logging in fresh...")
                COOKIES_FILE.unlink(missing_ok=True)
                await login(page)
            else:
                print("Session valid.")
        else:
            await login(page)

        await save_session(context)
        await post_thread(page, tweets)

        await page.wait_for_timeout(2000)
        await browser.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
    else:
        today = date.today().strftime("%Y-%m-%d")
        path = Path(f"content_output/{today}/twitter_thread.md")

    if not path.exists():
        print(f"ERROR: Thread file not found: {path}")
        sys.exit(1)

    asyncio.run(main(path))
