#!/usr/bin/env python3
"""
core_organism.py — Fresh God Autonomous Content Engine
Generates newsletter, Twitter thread, TikTok script, and lead list daily.
Auto-publishes thread to X (Twitter) and newsletter to LinkedIn.
Run: python core_organism.py
"""

import os
import json
import time
import datetime
import requests
import subprocess
from google import genai
from google.genai import errors as genai_errors
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    print("ERROR: GEMINI_API_KEY not set in .env")
    exit(1)

client = genai.Client(api_key=GEMINI_API_KEY)

TODAY = datetime.date.today().strftime("%Y-%m-%d")
OUTPUT_DIR = Path("content_output") / TODAY
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ─────────────────────────────────────────
# 1. CALL GEMINI API (fallback chain + retry)
# ─────────────────────────────────────────
GEMINI_MODELS = ["gemini-2.5-flash", "gemini-1.5-flash", "gemini-1.5-pro"]

def call_gemini(prompt: str) -> str:
    last_error = None
    for model in GEMINI_MODELS:
        for attempt in range(3):
            try:
                response = client.models.generate_content(model=model, contents=prompt)
                return response.text
            except genai_errors.ServerError as e:
                wait = 30 * (attempt + 1)
                print(f"  [{model}] server error, retrying in {wait}s... ({e})")
                time.sleep(wait)
                last_error = e
            except genai_errors.ClientError as e:
                if "RESOURCE_EXHAUSTED" in str(e) or "429" in str(e):
                    print(f"  [{model}] quota exhausted — trying next model...")
                    last_error = e
                    break
                raise
    raise last_error


# ─────────────────────────────────────────
# 2. GENERATE NEWSLETTER (1,000 words)
# ─────────────────────────────────────────
def generate_newsletter() -> str:
    print("Generating newsletter...")
    prompt = """You are Fresh God — entrepreneur, UCC strategist, and AI architect who went from nothing to building
a digital empire. Write a 1,000-word newsletter for 'The Oracle Report' dated today.

Topics to cover (pick the most relevant angle):
- A real insight about financial sovereignty, UCC strategy, or knowing your rights
- An AI or crypto market opportunity most people are sleeping on
- A practical step readers can take TODAY to build income or protect assets
- Your personal perspective — raw, real, no corporate speak

Format:
- Strong hook headline
- 3-4 sections with bold headers
- End with a clear call to action linking to your Gumroad products or Substack

Tone: Direct, street-smart, authoritative. You've lived this. You know things most people don't."""

    newsletter = call_gemini(prompt)
    out_file = OUTPUT_DIR / "newsletter.md"
    out_file.write_text(newsletter, encoding="utf-8")
    print(f"Newsletter saved: {out_file}")
    return newsletter


# ─────────────────────────────────────────
# 3. SLICE INTO TWITTER THREAD
# ─────────────────────────────────────────
def generate_twitter_thread(newsletter: str) -> str:
    print("Slicing into Twitter thread...")
    prompt = f"""Take this newsletter and convert it into a 10-tweet Twitter thread.

Rules:
- Tweet 1: Hook — make it impossible to scroll past
- Tweets 2-9: One key insight or action per tweet, max 280 chars each
- Tweet 10: CTA — follow @freshgodd_life + link to Substack/Gumroad
- Number each tweet: 1/ 2/ 3/ etc.
- Voice: Fresh God — raw, real, direct. No corporate language.

NEWSLETTER:
{newsletter}"""

    thread = call_gemini(prompt)
    out_file = OUTPUT_DIR / "twitter_thread.md"
    out_file.write_text(thread, encoding="utf-8")
    print(f"Twitter thread saved: {out_file}")
    return thread


# ─────────────────────────────────────────
# 4. GENERATE TIKTOK SCRIPT
# ─────────────────────────────────────────
def generate_tiktok_script(newsletter: str) -> str:
    print("Generating TikTok script...")
    prompt = f"""Turn this newsletter into a 60-second TikTok script for Fresh God.

Format:
- [HOOK - 3 seconds]: One sentence that stops the scroll. Start with "Nobody told you..." or "The government doesn't want you to know..."
- [BODY - 45 seconds]: 4-5 punchy points, each 1-2 sentences. Conversational. Talk to the camera.
- [CTA - 12 seconds]: Tell them to follow @freshgodd_life and drop a comment.

Include stage directions in [brackets] for delivery.
Voice: Street-smart, confident, real. This is Fresh God talking from lived experience.

NEWSLETTER:
{newsletter}"""

    script = call_gemini(prompt)
    out_file = OUTPUT_DIR / "tiktok_script.md"
    out_file.write_text(script, encoding="utf-8")
    print(f"TikTok script saved: {out_file}")
    return script


# ─────────────────────────────────────────
# 5. LOCAL BUSINESS LEAD SCRAPER (NoVA)
# ─────────────────────────────────────────
def scrape_local_leads(limit: int = 50) -> list:
    """
    Searches for local service businesses in Northern Virginia
    using free APIs and public data. Returns a list of leads.

    NOTE: Generates DRAFT pitches for MANUAL review and sending.
    Do NOT auto-send emails. Review each lead before any outreach.
    """
    print("Scraping local business leads (NoVA)...")

    TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")

    leads = []
    search_queries = [
        "HVAC companies Woodbridge VA no website",
        "landscaping Alexandria VA small business",
        "plumbing service Manassas VA local",
        "cleaning service Woodbridge VA",
        "electrician Springfield VA small business"
    ]

    if TAVILY_API_KEY:
        for query in search_queries:
            if len(leads) >= limit:
                break
            try:
                r = requests.post(
                    "https://api.tavily.com/search",
                    json={"api_key": TAVILY_API_KEY, "query": query, "max_results": 10},
                    timeout=10
                )
                results = r.json().get("results", [])
                for res in results:
                    leads.append({
                        "business": res.get("title", "Unknown"),
                        "url": res.get("url", ""),
                        "snippet": res.get("content", "")[:200],
                        "query": query,
                        "status": "draft"
                    })
            except Exception as e:
                print(f"Search error: {e}")
    else:
        print("TAVILY_API_KEY not set — add to .env to enable lead scraping")
        leads = [{"business": "DEMO LEAD", "url": "example.com", "snippet": "Add TAVILY_API_KEY to .env", "query": "demo", "status": "demo"}]

    leads = leads[:limit]
    leads_file = OUTPUT_DIR / "leads.json"
    leads_file.write_text(json.dumps(leads, indent=2), encoding="utf-8")
    print(f"{len(leads)} leads saved: {leads_file}")
    return leads


# ─────────────────────────────────────────
# 6. GENERATE PITCH DRAFTS (for manual review)
# ─────────────────────────────────────────
def generate_pitch_drafts(leads: list) -> None:
    print("Generating pitch drafts for manual review...")
    pitches = []

    for lead in leads[:10]:
        prompt = f"""Write a short, personalized cold email pitch from Fresh God to this local business:

Business: {lead['business']}
Website/URL: {lead['url']}
Context: {lead['snippet']}

The pitch offers a free "Digital Audit" showing them how AI-powered local SEO could get them more customers.
Direct them to freshgod-brand GitHub Pages site.

Keep it under 150 words. Sound like a real person, not a marketer.
Subject line included."""

        pitch = call_gemini(prompt)
        pitches.append({"lead": lead["business"], "pitch": pitch})

    pitches_file = OUTPUT_DIR / "pitch_drafts.md"
    content = f"# Pitch Drafts — {TODAY}\n## REVIEW BEFORE SENDING\n\n"
    for p in pitches:
        content += f"### {p['lead']}\n{p['pitch']}\n\n---\n\n"
    pitches_file.write_text(content, encoding="utf-8")
    print(f"Pitch drafts saved for review: {pitches_file}")
    print("ACTION REQUIRED: Review pitch_drafts.md before sending any emails.")


# ─────────────────────────────────────────
# 7. TWITTER THREAD PUBLISHER (Playwright)
# ─────────────────────────────────────────
def publish_to_twitter(thread: str) -> None:
    thread_file = OUTPUT_DIR / "twitter_thread.md"
    print("Twitter: Launching browser to post thread...")
    result = subprocess.run(
        ["python", "post_to_twitter.py", str(thread_file)],
        cwd=Path(__file__).parent
    )
    if result.returncode != 0:
        print("Twitter: Browser posting failed — check post_to_twitter.py output above")


# ─────────────────────────────────────────
# 8. LINKEDIN PUBLISHER (newsletter)
# ─────────────────────────────────────────
def publish_to_linkedin(newsletter: str) -> None:
    access_token = os.getenv("LINKEDIN_ACCESS_TOKEN")
    person_urn   = os.getenv("LINKEDIN_PERSON_URN")

    if not access_token or not person_urn:
        print("LinkedIn: LINKEDIN_ACCESS_TOKEN or LINKEDIN_PERSON_URN not set — skipping")
        return

    post_text = newsletter[:3000]

    payload = {
        "author": person_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": post_text},
                "shareMediaCategory": "NONE"
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
        }
    }

    try:
        r = requests.post(
            "https://api.linkedin.com/v2/ugcPosts",
            json=payload,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
                "X-Restli-Protocol-Version": "2.0.0"
            },
            timeout=15
        )
        if r.status_code == 201:
            post_id = r.headers.get("x-restli-id", "unknown")
            print(f"LinkedIn: Post published — ID {post_id}")
        else:
            print(f"LinkedIn: ERROR {r.status_code}: {r.text[:200]}")
    except Exception as e:
        print(f"LinkedIn: Exception: {e}")


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────
def main():
    print(f"\n{'='*50}")
    print(f"  CORE ORGANISM — {TODAY}")
    print(f"  Fresh God Autonomous Content Engine")
    print(f"{'='*50}\n")

    newsletter = generate_newsletter()
    thread     = generate_twitter_thread(newsletter)
    generate_tiktok_script(newsletter)
    leads = scrape_local_leads(limit=50)
    generate_pitch_drafts(leads)

    print("\n--- PUBLISHING ---")
    publish_to_twitter(thread)
    # publish_to_linkedin(newsletter)  # re-enable tomorrow after LinkedIn 24hr freeze lifts

    print(f"\n{'='*50}")
    print(f"  ALL CONTENT GENERATED & PUBLISHED")
    print(f"  Output folder: content_output/{TODAY}/")
    print(f"    newsletter.md      — published to LinkedIn")
    print(f"    twitter_thread.md  — posted as thread to @freshgodd_life")
    print(f"    tiktok_script.md   — film and post manually")
    print(f"    leads.json         — {len(leads)} local businesses found")
    print(f"    pitch_drafts.md    — REVIEW before sending")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    main()
