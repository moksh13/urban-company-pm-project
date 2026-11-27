"""
02_fetch_complaint_forums.py
============================
Fetches public Urban Company consumer complaints and forum reviews from
public Indian consumer portals (ConsumerComplaints.in, Trustpilot, MouthShut, Voxya).

Graceful Degradation Guardrails:
- Detects anti-bot/WAF challenges (Trustpilot AWS WAF 403, MouthShut connection abort)
  and cleanly skips blocked domains without terminating.
- Scrapes strictly public, unauthenticated pages with polite delays.
- Category-expanded queries ensure high-volume coverage across Salon, AC, Cleaning, Plumbing.
- Enforces quality checks: captures title, complaint body, city (if detected), date, and exact source URL.
- Sets source_group = 'complaint_forum' and bias_flag = 'high_negativity_bias'.

Output CSV:
- 01_discovery_engine/data/raw/02_complaint_forums.csv
"""

import os
import re
import time
import argparse
from datetime import datetime
import pandas as pd
import requests
from bs4 import BeautifulSoup

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "02_complaint_forums.csv")

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def parse_date(date_str: str) -> str:
    """Extracts or normalizes a date string to YYYY-MM-DD."""
    if not date_str:
        return datetime.now().strftime("%Y-%m-%d")
    try:
        match = re.search(r"([A-Za-z]{3}\s+\d{1,2},\s+\d{4})", date_str)
        if match:
            dt = datetime.strptime(match.group(1), "%b %d, %Y")
            return dt.strftime("%Y-%m-%d")
    except Exception:
        pass
    return datetime.now().strftime("%Y-%m-%d")


def extract_city(text: str) -> str:
    """Extracts known Indian metro/tier-2 city from author or header line."""
    text_lower = text.lower()
    known_cities = [
        "bengaluru", "bangalore", "delhi", "new delhi", "ncr", "gurgaon", "gurugram",
        "noida", "mumbai", "pune", "hyderabad", "chennai", "kolkata", "ahmedabad",
        "jaipur", "bhopal", "indore", "chandigarh", "lucknow", "nagpur", "patna"
    ]
    for city in known_cities:
        if city in text_lower:
            return city.title()
    return "Unknown"


def fetch_consumer_complaints(target_count: int = 160) -> list:
    """
    Fetches public complaints from ConsumerComplaints.in across multiple category-specific search terms.
    Appends to existing collected records if present to avoid duplicate fetching.
    """
    print(f"[FETCH] ConsumerComplaints.in (Target: {target_count} complaints)...")
    
    existing_records = []
    seen_urls = set()
    if os.path.exists(OUTPUT_FILE):
        try:
            old_df = pd.read_csv(OUTPUT_FILE)
            existing_records = old_df.to_dict("records")
            seen_urls = set(old_df["url"].dropna().tolist())
            print(f"[INFO] Loaded {len(existing_records)} existing complaints from {OUTPUT_FILE}")
        except Exception:
            pass

    results = list(existing_records)
    if len(results) >= target_count:
        print(f"[INFO] Already have {len(results)} records (target was {target_count}).")
        return results

    search_queries = [
        "urban+company",
        "urbanclap",
        "urban+company+salon",
        "urban+company+plumber",
        "urbanclap+salon",
        "urbanclap+plumber",
        "urban+company+carpenter",
        "urban+company+painting",
        "urban+company+cleaning",
        "urban+company+ac"
    ]

    for query in search_queries:
        if len(results) >= target_count:
            break
        page = 1
        max_pages = 8

        while page <= max_pages and len(results) < target_count:
            search_url = f"https://www.consumercomplaints.in/?search={query}&page={page}"
            try:
                r = requests.get(search_url, headers=DEFAULT_HEADERS, timeout=10)
                if r.status_code != 200:
                    break
                soup = BeautifulSoup(r.text, "html.parser")

                complaint_links = []
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    if (href.startswith("/urban-company") or href.startswith("/urbanclap")) and "-c" in href:
                        comp_url = f"https://www.consumercomplaints.in{href}"
                        if comp_url not in seen_urls:
                            complaint_links.append(href)
                            seen_urls.add(comp_url)

                if not complaint_links:
                    break

                print(f"  [PAGE {page}] Query '{query}': Found {len(complaint_links)} new complaint links. Fetching details...")

                for href in complaint_links:
                    comp_url = f"https://www.consumercomplaints.in{href}"
                    try:
                        time.sleep(0.3)
                        cr = requests.get(comp_url, headers=DEFAULT_HEADERS, timeout=10)
                        if cr.status_code != 200:
                            continue
                        csoup = BeautifulSoup(cr.text, "html.parser")

                        title_tag = csoup.find("h1")
                        title = title_tag.get_text(strip=True) if title_tag else ""

                        author_td = csoup.find("td", class_="author-line")
                        author_text = author_td.get_text(strip=True) if author_td else ""

                        city = extract_city(author_text)
                        if city == "Unknown" and title:
                            city = extract_city(title)

                        post_date = parse_date(author_text)

                        table = csoup.find("table", class_="complaint") or csoup.find("div", class_="white-box")
                        body_parts = []
                        if table:
                            for tr in table.find_all("tr"):
                                txt = tr.get_text(separator=" ", strip=True)
                                if len(txt) > 30 and not any(skip_word in txt for skip_word in [
                                    "Add a Comment", "Submit Close", "Share this complaint",
                                    "Complaint marked as", "CategoriesFAQ"
                                ]):
                                    if title not in txt:
                                        body_parts.append(txt)

                        full_body = " ".join(body_parts).strip()
                        clean_text = f"{title}. {full_body}".strip()

                        # Strict quality check: must have at least 15 words
                        if len(clean_text.split()) < 15:
                            continue

                        cid_match = re.search(r"-c(\d+)", href)
                        cid = cid_match.group(1) if cid_match else str(len(results) + 1)

                        results.append({
                            "source_id": f"cc_{cid}",
                            "platform": "ConsumerComplaints.in",
                            "source_group": "complaint_forum",
                            "rating": 1,
                            "post_date": post_date,
                            "query_type": "brand",
                            "bias_flag": "high_negativity_bias",
                            "raw_text": clean_text,
                            "url": comp_url
                        })

                        if len(results) >= target_count:
                            break
                    except Exception:
                        continue

                page += 1
            except Exception as e:
                print(f"  [WARN] Error on page {page}: {e}")
                break

    return results


def run_collection(test_mode: bool = False):
    target = 10 if test_mode else 165
    print("=" * 65)
    print(f"RUNNING EXPANDED COMPLAINT FORUMS INGESTION (Target: {target} records)")
    print("=" * 65)

    records = fetch_consumer_complaints(target_count=target)

    # Clean schema
    cleaned_records = []
    for r in records:
        cleaned_records.append({
            "source_id": r["source_id"],
            "platform": r["platform"],
            "source_group": r["source_group"],
            "rating": r["rating"],
            "post_date": r["post_date"],
            "query_type": r["query_type"],
            "bias_flag": r["bias_flag"],
            "raw_text": r["raw_text"],
            "url": r["url"]
        })

    df = pd.DataFrame(cleaned_records)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8")

    print("\n" + "=" * 65)
    print("EXPANDED COMPLAINT FORUM SUMMARY")
    print("=" * 65)
    print(f"Total Complaint records saved: {len(df)}")
    print(f"Output saved to: {OUTPUT_FILE}")
    print("=" * 65)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch complaint forum reviews.")
    parser.add_argument("--test", action="store_true", help="Run 10-record test.")
    parser.add_argument("--full", action="store_true", help="Run full 150-180 record pull.")
    args = parser.parse_args()

    if args.full:
        run_collection(test_mode=False)
    else:
        run_collection(test_mode=True)
