"""
01_fetch_app_reviews.py
=======================
Fetches and stratifies public Urban Company reviews from Google Play Store (India)
and Apple App Store (India) using public, permitted endpoints.

Stratification Targets (Full Run):
- 1-2 Stars: 300 reviews (minimum 20 words, verified friction/defect)
- 3 Stars:   450 reviews (minimum 15 words — highest signal for completed-job friction)
- 4-5 Stars: 450 reviews (minimum 25 words OR retention clues, verified non-sarcastic satisfaction)
Total Target: ~1,200 reviews

Data Quality Guardrails:
- Rating-Review Sentiment Incongruence check (flags/rejects accidental ratings or sarcasm).
- Word-count enforcement.
- Retention/category clue matching for 4-5 stars.
- Deduplication across platforms and text hashes.

Output CSV:
- 01_discovery_engine/data/raw/01_app_reviews.csv
"""

import os
import re
import argparse
from datetime import datetime
import pandas as pd
import requests
from google_play_scraper import reviews as gp_reviews, Sort

# Constants
PLAY_STORE_APP_ID = "com.urbanclap.urbanclap"
APP_STORE_APP_ID = "1032480595"
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "01_app_reviews.csv")

REPEAT_CLUE_WORDS = [
    "again", "second", "regular", "always", "next time",
    "local", "month", "year", "plumber", "salon",
    "ac", "clean", "only use", "every", "routine", "habit", "offline"
]

STRONG_NEGATIVE_WORDS = [
    "worst", "horrible", "terrible", "fraud", "scam", "pathetic",
    "cheated", "loot", "useless", "disaster", "never book", "do not book",
    "waste of money", "zero star", "poor service", "disgusting", "unprofessional"
]

STRONG_POSITIVE_WORDS = [
    "excellent", "awesome", "great service", "best service", "very good",
    "highly recommend", "loved it", "superb", "outstanding", "fantastic",
    "flawless", "polite", "professional", "satisfied"
]


def word_count(text: str) -> int:
    """Returns the word count of the text."""
    if not text:
        return 0
    return len(text.strip().split())


def matches_retention_clues(text: str) -> bool:
    """Checks whether the text contains any retention/category clue phrases."""
    text_lower = text.lower()
    return any(re.search(r"\b" + re.escape(word) + r"\b", text_lower) for word in REPEAT_CLUE_WORDS)


def detect_rating_mismatch(rating: int, text: str) -> bool:
    """
    Detects if the star rating directly contradicts the text sentiment:
    - 4-5 stars containing strong negative rants (sarcasm or misclicked 5-star).
    - 1-2 stars containing purely glowing praise without any complaint (misclicked 1-star).
    """
    text_lower = text.lower()
    neg_count = sum(1 for w in STRONG_NEGATIVE_WORDS if w in text_lower)
    pos_count = sum(1 for w in STRONG_POSITIVE_WORDS if w in text_lower)

    # High star rating but heavy negative rant
    if rating in (4, 5) and neg_count >= 2 and pos_count == 0:
        return True

    # Low star rating but purely glowing praise
    if rating in (1, 2) and pos_count >= 2 and neg_count == 0:
        return True

    return False


def passes_stratification_filter(rating: int, text: str) -> bool:
    """
    Validates whether a review meets the word count, signal, and congruence criteria:
    - Rejects rating-review mismatches.
    - 1-2 stars: >= 20 words
    - 3 stars: >= 15 words
    - 4-5 stars: >= 25 words OR contains repeat/category clues
    """
    # Guardrail: Check for obvious rating-sentiment contradictions
    if detect_rating_mismatch(rating, text):
        return False

    wc = word_count(text)
    if rating in (1, 2):
        return wc >= 20
    elif rating == 3:
        return wc >= 15
    elif rating in (4, 5):
        if wc >= 25 or matches_retention_clues(text):
            return True
        return False
    return False


def fetch_apple_reviews(max_pages: int = 10) -> list:
    """
    Fetches public customer reviews from Apple's official iTunes customer reviews RSS endpoint.
    """
    apple_results = []
    print(f"[INFO] Querying Apple App Store public RSS feed (up to {max_pages} pages)...")
    
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for page in range(1, max_pages + 1):
        url = f"https://itunes.apple.com/in/rss/customerreviews/page={page}/id={APP_STORE_APP_ID}/sortby=mostrecent/json"
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code != 200:
                break
            data = res.json()
            entries = data.get("feed", {}).get("entry", [])
            for entry in entries:
                if "im:rating" not in entry:
                    continue
                try:
                    review_id = entry.get("id", {}).get("label", "")
                    rating = int(entry.get("im:rating", {}).get("label", 0))
                    title = entry.get("title", {}).get("label", "")
                    content = entry.get("content", {}).get("label", "")
                    updated = entry.get("updated", {}).get("label", "")
                    
                    full_text = f"{title}. {content}".strip()
                    
                    try:
                        post_date = datetime.fromisoformat(updated.replace("Z", "+00:00")).strftime("%Y-%m-%d")
                    except Exception:
                        post_date = datetime.now().strftime("%Y-%m-%d")
                        
                    apple_results.append({
                        "source_id": f"ios_{review_id}",
                        "platform": "Apple App Store",
                        "source_group": "app_store",
                        "rating": rating,
                        "post_date": post_date,
                        "query_type": "brand",
                        "bias_flag": "stratified_app_review",
                        "raw_text": full_text,
                        "url": f"https://apps.apple.com/in/app/urban-company-home-services/id{APP_STORE_APP_ID}"
                    })
                except Exception:
                    continue
        except Exception as e:
            print(f"[WARN] Error fetching Apple page {page}: {e}")
            break
            
    print(f"[INFO] Fetched {len(apple_results)} raw reviews from Apple App Store.")
    return apple_results


def fetch_play_store_bucket(scores: list, target_count: int, already_collected: list, seen_texts: set) -> list:
    """
    Fetches public reviews for specific scores with pagination until target_count is reached.
    """
    collected = list(already_collected)
    batch_size = 150
    mismatch_dropped = 0
    
    for score in scores:
        continuation_token = None
        max_attempts = 15
        attempts = 0
        
        while len(collected) < target_count and attempts < max_attempts:
            attempts += 1
            try:
                batch, continuation_token = gp_reviews(
                    PLAY_STORE_APP_ID,
                    lang="en",
                    country="in",
                    sort=Sort.NEWEST,
                    count=batch_size,
                    filter_score_with=score,
                    continuation_token=continuation_token
                )
                if not batch:
                    break
                    
                for r in batch:
                    content = r.get("content", "").strip()
                    normalized = " ".join(content.lower().split()[:20])
                    
                    if normalized in seen_texts:
                        continue
                        
                    # Incongruence check
                    if detect_rating_mismatch(score, content):
                        mismatch_dropped += 1
                        continue
                        
                    if not passes_stratification_filter(score, content):
                        continue
                        
                    review_date = r.get("at")
                    date_str = review_date.strftime("%Y-%m-%d") if review_date else datetime.now().strftime("%Y-%m-%d")
                    review_id = r.get("reviewId", "")
                    
                    collected.append({
                        "source_id": f"gp_{review_id}",
                        "platform": "Google Play",
                        "source_group": "app_store",
                        "rating": score,
                        "post_date": date_str,
                        "query_type": "brand",
                        "bias_flag": "stratified_app_review",
                        "raw_text": content,
                        "url": f"https://play.google.com/store/apps/details?id={PLAY_STORE_APP_ID}&reviewId={review_id}"
                    })
                    seen_texts.add(normalized)
                    
                    if len(collected) >= target_count:
                        break
                        
                print(f"[PROGRESS] Score {score}★ | Current bucket count: {len(collected)}/{target_count} (Mismatches filtered: {mismatch_dropped})")
                
                if not continuation_token or len(collected) >= target_count:
                    break
            except Exception as e:
                print(f"[WARN] Error fetching Play Store score {score}: {e}")
                break
                
    return collected


def run_collection(test_mode: bool = False):
    """
    Orchestrates stratified sampling across both platforms with mismatch filtering.
    """
    if test_mode:
        targets = {
            "bucket_1_2": 10,
            "bucket_3": 10,
            "bucket_4_5": 10
        }
        print("=" * 60)
        print("RUNNING IN TEST MODE (30 Reviews Total: 10 per bucket)")
        print("=" * 60)
    else:
        targets = {
            "bucket_1_2": 300,
            "bucket_3": 450,
            "bucket_4_5": 450
        }
        print("=" * 60)
        print("RUNNING IN FULL STRATIFIED MODE (~1,200 Reviews Total)")
        print(f"Target 1-2 Stars: {targets['bucket_1_2']} reviews (min 20 words)")
        print(f"Target 3 Stars:   {targets['bucket_3']} reviews (min 15 words)")
        print(f"Target 4-5 Stars: {targets['bucket_4_5']} reviews (min 25 words or clue words)")
        print("Enforcing: Rating-Review Sentiment Congruence (filtering sarcastic/misclicked ratings)")
        print("=" * 60)

    collected_1_2 = []
    collected_3 = []
    collected_4_5 = []
    seen_texts = set()
    mismatches_filtered = 0

    # 1. Ingest Apple Store reviews first
    apple_reviews = fetch_apple_reviews(max_pages=3 if test_mode else 10)
    for rev in apple_reviews:
        text = rev["raw_text"]
        normalized = " ".join(text.lower().split()[:20])
        if normalized in seen_texts:
            continue
            
        rating = rev["rating"]
        if detect_rating_mismatch(rating, text):
            mismatches_filtered += 1
            continue
            
        if not passes_stratification_filter(rating, text):
            continue
            
        if rating in (1, 2) and len(collected_1_2) < targets["bucket_1_2"]:
            collected_1_2.append(rev)
            seen_texts.add(normalized)
        elif rating == 3 and len(collected_3) < targets["bucket_3"]:
            collected_3.append(rev)
            seen_texts.add(normalized)
        elif rating in (4, 5) and len(collected_4_5) < targets["bucket_4_5"]:
            collected_4_5.append(rev)
            seen_texts.add(normalized)

    print(f"\n[PROGRESS] After Apple App Store:")
    print(f"  Bucket 1-2 Stars: {len(collected_1_2)}/{targets['bucket_1_2']}")
    print(f"  Bucket 3 Stars:   {len(collected_3)}/{targets['bucket_3']}")
    print(f"  Bucket 4-5 Stars: {len(collected_4_5)}/{targets['bucket_4_5']}")
    print(f"  Mismatched ratings filtered out: {mismatches_filtered}")

    # 2. Ingest Google Play reviews per bucket
    print("\n[INFO] Fetching Google Play Store stratified reviews...")
    if len(collected_1_2) < targets["bucket_1_2"]:
        print(f"--> Collecting 1-2 Star Reviews...")
        collected_1_2 = fetch_play_store_bucket([1, 2], targets["bucket_1_2"], collected_1_2, seen_texts)

    if len(collected_3) < targets["bucket_3"]:
        print(f"--> Collecting 3 Star Reviews...")
        collected_3 = fetch_play_store_bucket([3], targets["bucket_3"], collected_3, seen_texts)

    if len(collected_4_5) < targets["bucket_4_5"]:
        print(f"--> Collecting 4-5 Star Reviews...")
        collected_4_5 = fetch_play_store_bucket([4, 5], targets["bucket_4_5"], collected_4_5, seen_texts)

    all_reviews = collected_1_2 + collected_3 + collected_4_5
    df = pd.DataFrame(all_reviews)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    print("\n" + "=" * 60)
    print("FINAL STRATIFIED COLLECTION SUMMARY")
    print("=" * 60)
    print(f"Total reviews saved: {len(df)}")
    print(f"Bucket 1-2 Stars (Defect/Friction):   {len(collected_1_2)}")
    print(f"Bucket 3 Stars   (Torn/Friction):     {len(collected_3)}")
    print(f"Bucket 4-5 Stars (Satisfied/Habits):  {len(collected_4_5)}")
    print(f"Output location: {OUTPUT_FILE}")
    print("=" * 60)

    # Breakdown by platform
    print("\nPlatform Breakdown:")
    print(df["platform"].value_counts().to_string())

    # Breakdown by star rating
    print("\nExact Star Rating Breakdown:")
    print(df["rating"].value_counts().sort_index().to_string())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch and stratify Urban Company reviews.")
    parser.add_argument("--test", action="store_true", help="Run 30-review sample test.")
    parser.add_argument("--full", action="store_true", help="Run full 1,200-review collection.")
    args = parser.parse_args()

    if args.full:
        run_collection(test_mode=False)
    else:
        run_collection(test_mode=True)
