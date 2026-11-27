"""
05_parse_investor_docs.py
=========================
Downloads and parses Urban Company's public quarterly financial documents:
- Shareholders' Letters (Q2 FY27, Q1 FY27, Q4 FY26, Q3 FY26)
- Earnings Call Transcripts (Q2 FY27, Q1 FY27, Q4 FY26)

Target Metrics & Extraction Topics:
1. Repeat NTV & Customer Cohorts (Repeat rate, ~84% NTV benchmark, frequency)
2. Cross-Category Adoption (Beauty vs Home repairs vs Native RO vs InstaHelp)
3. Seasonality & City Tiers (Summer AC surge, Diwali deep cleaning, Tier-1 vs Tier-2)
4. Management Commentary on Churn & Retention (Why customers book again or drop off)

Output:
- 01_discovery_engine/data/investor_docs/*.pdf
- 01_discovery_engine/data/processed/investor_ground_truth.csv
"""

import os
import re
import pandas as pd
import requests
from pypdf import PdfReader

DOCS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "investor_docs")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "investor_ground_truth.csv")

# Public document URLs verified from https://investorrelations.urbancompany.com
INVESTOR_DOCS = [
    {
        "filename": "Shareholders_Letter_Q2_FY27.pdf",
        "quarter": "Q2 FY27",
        "doc_type": "Shareholders_Letter",
        "url": "https://uc-investor-reports.s3.ap-southeast-1.amazonaws.com/Urban_Company_Shareholders%27_Letter_and_Results_Q2_FY27.pdf"
    },
    {
        "filename": "Shareholders_Letter_Q1_FY27.pdf",
        "quarter": "Q1 FY27",
        "doc_type": "Shareholders_Letter",
        "url": "https://uc-investor-reports.s3.ap-southeast-1.amazonaws.com/Urban_Company_Shareholders%27_Letter_and_Results_Q1_FY27.pdf"
    },
    {
        "filename": "Shareholders_Letter_Q4_FY26.pdf",
        "quarter": "Q4 FY26",
        "doc_type": "Shareholders_Letter",
        "url": "https://uc-investor-reports.s3.ap-southeast-1.amazonaws.com/Urban_Company_Shareholders%27_Letter_and_Results_Q4_FY26.pdf"
    },
    {
        "filename": "Shareholders_Letter_Q3_FY26.pdf",
        "quarter": "Q3 FY26",
        "doc_type": "Shareholders_Letter",
        "url": "https://uc-investor-reports.s3.ap-southeast-1.amazonaws.com/Urban+Company+Shareholders%27+Letter+and+Results+Q3+FY26.pdf"
    },
    {
        "filename": "Earnings_Call_Transcript_Q2_FY27.pdf",
        "quarter": "Q2 FY27",
        "doc_type": "Earnings_Call_Transcript",
        "url": "https://uc-investor-reports.s3.ap-southeast-1.amazonaws.com/Q2%20FY27%20Earnings%20Conference%20Call%20Transcript.pdf"
    },
    {
        "filename": "Earnings_Call_Transcript_Q1_FY27.pdf",
        "quarter": "Q1 FY27",
        "doc_type": "Earnings_Call_Transcript",
        "url": "https://uc-investor-reports.s3.ap-southeast-1.amazonaws.com/Q1_FY27_Earnings_Conference_Call_Transcript.pdf"
    },
    {
        "filename": "Earnings_Call_Transcript_Q4_FY26.pdf",
        "quarter": "Q4 FY26",
        "doc_type": "Earnings_Call_Transcript",
        "url": "https://uc-investor-reports.s3.amazonaws.com/Urban_Company_Earnings_Call_Transcript_Q4_FY26.pdf"
    }
]

# Topic Keyword Filters
TOPIC_PATTERNS = {
    "repeat_cohort_ntv": [
        r"\brepeat\b", r"\bretention\b", r"\bcohort\b", r"\b84%\b", r"\bntv\b",
        r"\bfrequency\b", r"\brepeat customer", r"\brepeat booking"
    ],
    "cross_category_adoption": [
        r"\bcross[- ]category\b", r"\binstahelp\b", r"\bnative\b", r"\bmulti[- ]category\b",
        r"\bwater purifier\b", r"\bexpansion\b", r"\bcore category\b"
    ],
    "seasonality_and_geography": [
        r"\bseasonality\b", r"\bsummer\b", r"\bdiwali\b", r"\bmonsoon\b",
        r"\btier[- ]1\b", r"\btier[- ]2\b", r"\bmetro\b", r"\bac service\b"
    ],
    "churn_and_unit_economics": [
        r"\bchurn\b", r"\bdormant\b", r"\bdisintermediation\b", r"\bpartner earnings\b",
        r"\btake[- ]rate\b", r"\bnet transaction value\b", r"\bmargin\b"
    ]
}


def download_file(url: str, dest_path: str):
    """Downloads a public PDF file with progress reporting."""
    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 10000:
        print(f"  [CACHE] File exists: {os.path.basename(dest_path)}")
        return True
    print(f"  [DOWNLOAD] Fetching {os.path.basename(dest_path)} from {url}...")
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        r = requests.get(url, headers=headers, stream=True, timeout=25)
        if r.status_code == 200:
            with open(dest_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=65536):
                    if chunk:
                        f.write(chunk)
            print(f"  [SUCCESS] Saved {os.path.basename(dest_path)} ({os.path.getsize(dest_path)} bytes)")
            return True
        else:
            print(f"  [WARN] HTTP {r.status_code} while downloading {url}")
            return False
    except Exception as e:
        print(f"  [ERROR] Download failed: {e}")
        return False


def extract_topic_excerpts(text: str) -> list[tuple[str, str]]:
    """
    Scans text for topic patterns and extracts surrounding paragraph context.
    Returns list of (topic_tag, excerpt).
    """
    results = []
    # Split by double newlines or paragraph breaks
    paragraphs = re.split(r"\n\s*\n", text)
    
    for p in paragraphs:
        p_clean = " ".join(p.split()).strip()
        if len(p_clean) < 40:
            continue
            
        p_lower = p_clean.lower()
        matched_topics = set()
        for topic, patterns in TOPIC_PATTERNS.items():
            if any(re.search(pat, p_lower) for pat in patterns):
                matched_topics.add(topic)
                
        for t in matched_topics:
            results.append((t, p_clean))
            
    return results


def process_all_investor_docs():
    os.makedirs(DOCS_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    print("=" * 65)
    print("URBAN COMPANY INVESTOR DISCLOSURES INGESTION & EXTRACTION")
    print("=" * 65)
    
    # 1. Download documents
    downloaded_docs = []
    for doc in INVESTOR_DOCS:
        local_path = os.path.join(DOCS_DIR, doc["filename"])
        if download_file(doc["url"], local_path):
            downloaded_docs.append({**doc, "local_path": local_path})
            
    print(f"\n[INFO] {len(downloaded_docs)} of {len(INVESTOR_DOCS)} investor PDFs ready for parsing.")
    
    # 2. Parse PDFs using pypdf
    extracted_records = []
    
    for doc in downloaded_docs:
        print(f"\n[PARSING] {doc['filename']} ({doc['quarter']})...")
        try:
            reader = PdfReader(doc["local_path"])
            total_pages = len(reader.pages)
            doc_excerpts = 0
            
            for page_idx, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text() or ""
                matches = extract_topic_excerpts(page_text)
                
                for topic_tag, excerpt in matches:
                    extracted_records.append({
                        "document_name": doc["filename"],
                        "quarter": doc["quarter"],
                        "page_number": page_idx,
                        "topic_tag": topic_tag,
                        "exact_excerpt": excerpt
                    })
                    doc_excerpts += 1
                    
            print(f"  --> Extracted {doc_excerpts} grounded excerpts across {total_pages} pages.")
        except Exception as e:
            print(f"  [ERROR] Failed to parse {doc['filename']}: {e}")
            
    df = pd.DataFrame(extracted_records)
    
    # Deduplicate near-identical paragraphs
    if not df.empty:
        df["excerpt_prefix"] = df["exact_excerpt"].apply(lambda x: x[:80].lower())
        df = df.drop_duplicates(subset=["document_name", "page_number", "topic_tag", "excerpt_prefix"])
        df = df.drop(columns=["excerpt_prefix"])
        
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8")
    
    print("\n" + "=" * 65)
    print("INVESTOR GROUND TRUTH SUMMARY")
    print("=" * 65)
    print(f"Total Grounded Excerpts Extracted: {len(df)}")
    print(f"Output saved to: {OUTPUT_CSV}")
    print("\nExcerpts by Topic:")
    print(df["topic_tag"].value_counts().to_string())
    print("\nExcerpts by Quarter:")
    print(df["quarter"].value_counts().to_string())
    print("=" * 65)
    
    # Print plain-English benchmark summary
    print("\n--- PLAIN-ENGLISH STRATEGIC BENCHMARKS FROM INVESTOR REPORTS ---")
    topics = {
        "repeat_cohort_ntv": "Repeat Customers, NTV & Cohorts",
        "cross_category_adoption": "Cross-Category & Product Adoption (Native, InstaHelp)",
        "seasonality_and_geography": "Seasonality & Geography (Summer AC, Diwali, Metro)",
        "churn_and_unit_economics": "Churn, Unit Economics & Retention"
    }
    
    for topic_key, topic_label in topics.items():
        sample = df[df["topic_tag"] == topic_key]
        if not sample.empty:
            print(f"\n[KEY BENCHMARK: {topic_label.upper()}]")
            first_row = sample.iloc[0]
            print(f"Source: {first_row['document_name']} ({first_row['quarter']}, Page {first_row['page_number']})")
            print(f"Excerpt: \"{first_row['exact_excerpt'][:280]}...\"")


if __name__ == "__main__":
    process_all_investor_docs()
