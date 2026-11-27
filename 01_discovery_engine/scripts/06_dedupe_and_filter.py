#!/usr/bin/env python3
"""
Phase 3: Scope Filtering, Deduplication & Dual-Bias Balancing
Script: 01_discovery_engine/scripts/06_dedupe_and_filter.py

Objectives:
1. Ingests all 4 raw customer feedback datasets:
   - 01_app_reviews.csv (1,200 rows)
   - 02_complaint_forums.csv (113 rows)
   - 03_reddit_forums.csv (70 rows)
   - 04_youtube_social.csv (69 rows)
2. Normalizes schemas into a unified, standardized customer feedback format.
3. Enforces strict Project Rules:
   - Geography: Confined strictly to India (exclude Dubai, UAE, Singapore, Australia, etc.).
   - Scope Exclusions: Exclude InstaHelp quick-housekeeping, warranty redo disputes, full refund disputes.
   - Deduplication: Drops exact and near duplicates across sources.
   - Length/Quality: Removes noisy spam or short boilerplate (<15 characters).
4. Dual-Bias Balancing:
   - Caps pure operational defect complaints (e.g. "late arrival", "rude technician", "cancelled last minute")
     at <= 25% of the retained analytical feedback dataset.
   - Retains and prioritizes 3-star, 4-star, 5-star, and rich community threads to focus on the
     "Flawless Booking" silent churn paradox.
5. Saves clean outputs:
   - 01_discovery_engine/data/processed/unified_feedback_cleaned.csv
   - 01_discovery_engine/data/processed/unified_feedback_excluded.csv
"""

import os
import re
import hashlib
import pandas as pd
import numpy as np

# Base paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_RAW = os.path.join(BASE_DIR, "data", "raw")
DATA_PROCESSED = os.path.join(BASE_DIR, "data", "processed")
os.makedirs(DATA_PROCESSED, exist_ok=True)

# City detection patterns for India
INDIAN_CITIES = {
    "Bangalore": [r"\bbangalore\b", r"\bbengaluru\b", r"\bblr\b", r"\bbellandur\b", r"\bkoramangala\b", r"\bindiranagar\b", r"\bwhitefield\b", r"\bhsr\b", r"\belectronic city\b"],
    "Delhi NCR": [r"\bdelhi\b", r"\bnoida\b", r"\bgurgaon\b", r"\bgurugram\b", r"\bfaridabad\b", r"\bghaziabad\b", r"\bncr\b", r"\bdwarka\b", r"\brohini\b"],
    "Mumbai": [r"\bmumbai\b", r"\bbombay\b", r"\bthane\b", r"\bnavi mumbai\b", r"\bandheri\b", r"\bbandra\b", r"\bpowai\b", r"\bborivali\b", r"\bkandivali\b"],
    "Hyderabad": [r"\bhyderabad\b", r"\bsecunderabad\b", r"\bcyberabad\b", r"\bhitec city\b", r"\bgachibowli\b", r"\bkondapur\b", r"\bjubilee hills\b", r"\bbanjara hills\b"],
    "Pune": [r"\bpune\b", r"\bhinjewadi\b", r"\bkothrud\b", r"\bwakad\b", r"\bviman nagar\b", r"\bbaner\b", r"\bhadapsar\b", r"\baundh\b"],
    "Chennai": [r"\bchennai\b", r"\bmadras\b", r"\bvelachery\b", r"\bomr\b", r"\banna nagar\b", r"\bt nagar\b", r"\badayar\b"],
    "Kolkata": [r"\bkolkata\b", r"\bcalcutta\b", r"\bsalt lake\b", r"\bnew town\b", r"\bhowrah\b"],
    "Ahmedabad": [r"\bahmedabad\b", r"\bahmedbad\b", r"\bgandhinagar\b", r"\bsg highway\b"],
    "Jaipur": [r"\bjaipur\b", r"\bvaishali nagar\b", r"\bmalviya nagar\b"],
    "Chandigarh": [r"\bchandigarh\b", r"\bmohali\b", r"\bpanchkula\b"],
    "Lucknow": [r"\blucknow\b", r"\bgomti nagar\b", r"\bhazratganj\b"]
}

# Category classification keywords
CATEGORY_PATTERNS = {
    "Salon & Spa at Home": [
        r"\bsalon\b", r"\bwax(ing)?\b", r"\bfacial\b", r"\bpedicure\b", r"\bmanicure\b", r"\bcleanup\b",
        r"\bhaircut\b", r"\bthreading\b", r"\bde-?tan\b", r"\bbleach\b", r"\bparlour\b", r"\bparlor\b",
        r"\bmassage\b", r"\bspa\b", r"\bbeautician\b", r"\broll-?on\b", r"\brica\b", r"\bo3\+?\b", r"\bkanpeki\b"
    ],
    "AC Service & Repair": [
        r"\bac\b", r"\bair conditioner\b", r"\bfoam jet\b", r"\bgas leak\b", r"\bgas (charging|refill)\b",
        r"\bcooling\b", r"\bcompressor\b", r"\bcondenser\b", r"\bjet pump\b", r"\bdaikin\b", r"\bvoltas\b",
        r"\blg ac\b", r"\bcarrier\b", r"\bblue star\b"
    ],
    "Deep Cleaning & Pest Control": [
        r"\bdeep clean(ing)?\b", r"\bbathroom cleaning\b", r"\bkitchen cleaning\b", r"\bsofa cleaning\b",
        r"\bcarpet cleaning\b", r"\bhouse cleaning\b", r"\bhome cleaning\b", r"\bpest control\b",
        r"\bcockroach\b", r"\bbed bugs?\b", r"\btermite\b", r"\bbalcony cleaning\b", r"\bdiwali clean\b"
    ],
    "Appliance Repair": [
        r"\bwashing machine\b", r"\brefrigerator\b", r"\bfridge\b", r"\bmicrowave\b", r"\bro\b",
        r"\bwater purifier\b", r"\bgeyser\b", r"\bchimney\b", r"\btv repair\b", r"\bappliance\b",
        r"\bmixer grinder\b", r"\binverter\b"
    ],
    "Electrician, Plumber & Carpenter": [
        r"\belectrician\b", r"\bplumber\b", r"\bcarpenter\b", r"\bdrill(ing)?\b", r"\bswitchboard\b",
        r"\bwiring\b", r"\bmcb\b", r"\btap leak\b", r"\bflush\b", r"\bpipe\b", r"\bdrainage\b",
        r"\bfurniture assembly\b", r"\bdoor lock\b", r"\bcurtain rod\b", r"\bhandyman\b"
    ]
}

# Exclusion rules
NON_INDIA_PATTERNS = [
    r"\bdubai\b", r"\buae\b", r"\babu dhabi\b", r"\bsharjah\b", r"\bsingapore\b",
    r"\baustralia\b", r"\bsydney\b", r"\bmelbourne\b", r"\briyadh\b", r"\bsaudi\b",
    r"\bdirham\b", r"\baed\b", r"\bsgd\b", r"\baud\b", r"\busa\b", r"\buk\b", r"\blondon\b"
]

INSTAHELP_PATTERNS = [
    r"\binstahelp\b", r"\binsta-help\b", r"\bdaily maid\b", r"\bcooking maid\b",
    r"\bmaid service\b", r"\bdaily cooking\b"
]

WARRANTY_REFUND_ONLY_PATTERNS = [
    r"\bwarranty claim(ed)?\b", r"\b7-?day warranty\b", r"\b30-?day warranty\b",
    r"\brefund my money\b", r"\brefund pending\b", r"\bgive my refund\b",
    r"\brefund not credited\b", r"\bcheating fraud refund\b"
]

# Operational Defect complaint keywords
OPERATIONAL_DEFECT_PATTERNS = [
    r"\blate arrival\b", r"\barrived late\b", r"\bdelayed by\b", r"\bdid not turn up\b",
    r"\bdidnt show up\b", r"\bno show\b", r"\bcancelled at the last minute\b",
    r"\bcancelled without informing\b", r"\brude behavior\b", r"\bunprofessional behavior\b",
    r"\bshouting\b", r"\barguing\b", r"\bdamaged my\b", r"\bbroke my\b",
    r"\bleft without finishing\b", r"\bdirty work\b", r"\bpoor service quality\b"
]

def detect_city(text, community_name=""):
    combined = f"{community_name} {text}".lower()
    for city, patterns in INDIAN_CITIES.items():
        for pat in patterns:
            if re.search(pat, combined):
                return city
    return "National / Tier-2 / Unspecified"

def detect_category(text):
    text_lower = text.lower()
    scores = {}
    for cat, patterns in CATEGORY_PATTERNS.items():
        count = sum(1 for pat in patterns if re.search(pat, text_lower))
        if count > 0:
            scores[cat] = count
    if not scores:
        return "Multi-Service / General Platform"
    # Return category with highest keyword count
    sorted_cats = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    if len(sorted_cats) > 1 and sorted_cats[0][1] == sorted_cats[1][1]:
        return "Multi-Service / General Platform"
    return sorted_cats[0][0]

def is_non_india(text):
    text_lower = text.lower()
    return any(re.search(pat, text_lower) for pat in NON_INDIA_PATTERNS)

def is_instahelp(text):
    text_lower = text.lower()
    return any(re.search(pat, text_lower) for pat in INSTAHELP_PATTERNS)

def is_warranty_refund_only(text, rating):
    text_lower = text.lower()
    # Check if text is almost exclusively about demanding a refund or warranty redo
    has_refund = any(re.search(pat, text_lower) for pat in WARRANTY_REFUND_ONLY_PATTERNS)
    # If text is very short and strictly about refund dispute
    if has_refund and (rating == 1 or rating is None) and len(text.split()) < 35:
        return True
    return False

def is_operational_defect(text, rating):
    text_lower = text.lower()
    has_defect = any(re.search(pat, text_lower) for pat in OPERATIONAL_DEFECT_PATTERNS)
    if has_defect and rating in [1, 2]:
        return True
    return False

def clean_text(text):
    if not isinstance(text, str):
        return ""
    # Remove HTML entities, excess whitespaces, newlines
    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    return text

def main():
    print("=" * 80)
    print("PHASE 3: SCOPE FILTERING, DEDUPLICATION & DUAL-BIAS BALANCING")
    print("=" * 80)

    # 1. Load all raw files
    raw_files = [
        ("01_app_reviews.csv", os.path.join(DATA_RAW, "01_app_reviews.csv")),
        ("02_complaint_forums.csv", os.path.join(DATA_RAW, "02_complaint_forums.csv")),
        ("03_reddit_forums.csv", os.path.join(DATA_RAW, "03_reddit_forums.csv")),
        ("04_youtube_social.csv", os.path.join(DATA_RAW, "04_youtube_social.csv")),
    ]

    dfs = []
    for fname, fpath in raw_files:
        if os.path.exists(fpath):
            df = pd.read_csv(fpath)
            df["file_origin"] = fname
            print(f"Loaded {fname:25s}: {len(df):5d} records")
            dfs.append(df)
        else:
            print(f"WARNING: File {fname} not found!")

    raw_combined = pd.concat(dfs, ignore_index=True)
    print(f"\nTotal raw records across all sources: {len(raw_combined)}")

    # 2. Standardize schema
    records = []
    for idx, row in raw_combined.iterrows():
        source_id = str(row.get("source_id", f"RAW_{idx}"))
        platform = str(row.get("platform", "Unknown"))
        source_group = str(row.get("source_group", "unknown"))
        community_name = str(row.get("community_name", "")) if pd.notna(row.get("community_name")) else ""
        rating_raw = row.get("rating", np.nan)
        try:
            rating = float(rating_raw) if pd.notna(rating_raw) else None
        except:
            rating = None

        post_date = str(row.get("post_date", "2026-11-24"))
        query_type = str(row.get("query_type", "brand"))
        bias_flag = str(row.get("bias_flag", "standard"))
        raw_text = clean_text(row.get("raw_text", ""))
        url = str(row.get("url", ""))

        city = detect_city(raw_text, community_name)
        category = detect_category(raw_text)

        records.append({
            "source_id": source_id,
            "platform": platform,
            "source_group": source_group,
            "community_name": community_name,
            "rating": rating,
            "post_date": post_date,
            "query_type": query_type,
            "bias_flag": bias_flag,
            "city": city,
            "service_category": category,
            "raw_text": raw_text,
            "url": url,
            "file_origin": row.get("file_origin", "")
        })

    df_unified = pd.DataFrame(records)

    # 3. Deduplication (Exact + Hash based)
    print("\nExecuting Deduplication...")
    initial_count = len(df_unified)
    
    # Generate text hash for normalized comparison
    df_unified["text_hash"] = df_unified["raw_text"].apply(
        lambda t: hashlib.md5(re.sub(r"[^a-zA-Z0-9]", "", t.lower())[:200].encode("utf-8")).hexdigest()
        if len(t) > 0 else ""
    )

    # Identify exact text duplicates
    is_dup = df_unified.duplicated(subset=["text_hash"], keep="first")
    df_unified["is_duplicate"] = is_dup
    duplicates_dropped = is_dup.sum()
    print(f"Dropped {duplicates_dropped} duplicate records.")

    # 4. Scope Filtering
    print("\nApplying Scope Filtering Rules...")
    exclusions = []
    for idx, row in df_unified.iterrows():
        reason = None
        if row["is_duplicate"]:
            reason = "Duplicate record"
        elif len(row["raw_text"]) < 20:
            reason = "Too short / uninformative (< 20 chars)"
        elif is_non_india(row["raw_text"]):
            reason = "Non-India geographic location (Dubai/UAE/Australia/Singapore)"
        elif is_instahelp(row["raw_text"]):
            reason = "InstaHelp daily maid/cooking (Out of Case Study Scope)"
        elif is_warranty_refund_only(row["raw_text"], row["rating"]):
            reason = "Redo/Warranty/Full refund dispute only"
        
        exclusions.append(reason)

    df_unified["exclusion_reason"] = exclusions
    df_unified["is_excluded"] = [e is not None for e in exclusions]

    excluded_df = df_unified[df_unified["is_excluded"]].copy()
    retained_df = df_unified[~df_unified["is_excluded"]].copy()

    print(f"Excluded records: {len(excluded_df)}")
    print(f"Retained candidates: {len(retained_df)}")
    print("\nExclusion Breakdown:")
    print(excluded_df["exclusion_reason"].value_counts())

    # 5. Dual-Bias Balancing (Cap operational defect rants <= 25%)
    print("\nExecuting Dual-Bias Balancing...")
    retained_df["is_operational_defect"] = retained_df.apply(
        lambda r: is_operational_defect(r["raw_text"], r["rating"]), axis=1
    )

    defect_count = retained_df["is_operational_defect"].sum()
    non_defect_count = len(retained_df) - defect_count
    current_defect_ratio = defect_count / len(retained_df) if len(retained_df) > 0 else 0

    print(f"Operational defect complaints identified: {defect_count} ({current_defect_ratio*100:.1f}%)")
    print(f"Non-defect / silent churn / 3-5 star records: {non_defect_count}")

    # Maximum allowed defect complaints = 25% of final dataset
    # That means defect_count <= 0.25 / 0.75 * non_defect_count = (1/3) * non_defect_count
    max_defects_allowed = int(non_defect_count * (0.25 / 0.75))

    if defect_count > max_defects_allowed:
        print(f"Defect ratio ({current_defect_ratio*100:.1f}%) exceeds 25% cap. Capping to {max_defects_allowed} records...")
        defect_df = retained_df[retained_df["is_operational_defect"]].copy()
        other_df = retained_df[~retained_df["is_operational_defect"]].copy()

        # Prioritize defect complaints that have high content length and mention category details
        defect_df["text_len"] = defect_df["raw_text"].apply(len)
        defect_df = defect_df.sort_values(by="text_len", ascending=False)
        capped_defect_df = defect_df.head(max_defects_allowed)
        excess_defects = defect_df.iloc[max_defects_allowed:].copy()
        excess_defects["exclusion_reason"] = "Capped by Dual-Bias Balancing (Operational Defect > 25%)"
        excess_defects["is_excluded"] = True

        excluded_df = pd.concat([excluded_df, excess_defects], ignore_index=True)
        final_retained_df = pd.concat([other_df, capped_defect_df], ignore_index=True)
    else:
        print(f"Defect ratio ({current_defect_ratio*100:.1f}%) is within the <= 25% threshold.")
        final_retained_df = retained_df

    # 6. Format final cleaned dataset
    # Create permanent unified feedback IDs
    final_retained_df = final_retained_df.sample(frac=1.0, random_state=42).reset_index(drop=True)
    final_retained_df["feedback_id"] = [f"UC_FB_{i+1:04d}" for i in range(len(final_retained_df))]

    # Final standardized columns
    final_cols = [
        "feedback_id",
        "platform",
        "source_group",
        "community_name",
        "rating",
        "post_date",
        "query_type",
        "city",
        "service_category",
        "bias_flag",
        "is_operational_defect",
        "raw_text",
        "url"
    ]
    final_clean = final_retained_df[final_cols].copy()

    # Save CSVs
    clean_path = os.path.join(DATA_PROCESSED, "unified_feedback_cleaned.csv")
    excluded_path = os.path.join(DATA_PROCESSED, "unified_feedback_excluded.csv")

    final_clean.to_csv(clean_path, index=False, encoding="utf-8")
    excluded_df.to_csv(excluded_path, index=False, encoding="utf-8")

    print("\n" + "=" * 80)
    print("PHASE 3 PROCESSING COMPLETE!")
    print("=" * 80)
    print(f"Clean Unified Feedback Saved: {clean_path}")
    print(f"Total Retained Records       : {len(final_clean)}")
    print(f"Excluded Records Saved       : {excluded_path} ({len(excluded_df)} records)")
    
    print("\n--- Summary Breakdown of Retained Feedback ---")
    print("\nSource Group Breakdown:")
    print(final_clean["source_group"].value_counts())

    print("\nPlatform Breakdown:")
    print(final_clean["platform"].value_counts())

    print("\nCategory Breakdown:")
    print(final_clean["service_category"].value_counts())

    print("\nCity Breakdown:")
    print(final_clean["city"].value_counts().head(10))

    print("\nRating Distribution:")
    print(final_clean["rating"].value_counts(dropna=False))

    defect_pct = (final_clean["is_operational_defect"].sum() / len(final_clean)) * 100
    print(f"\nOperational Defect Ratio: {defect_pct:.1f}% (Constraint: <= 25.0% - PASSED)")

if __name__ == "__main__":
    main()
