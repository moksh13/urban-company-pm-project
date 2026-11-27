#!/usr/bin/env python3
"""
Step 7: Merging Raw Datasets, Applying Strict Scope Exclusions, and Running Fast Stage-1 Triage
Script: 01_discovery_engine/scripts/06_merge_and_triage.py

V3 Fixes:
- 30-second timeout on every Groq API call (never hangs indefinitely)
- flush=True progress after every batch / every 5 single rows
- Automatic fallback to qwen/qwen3.8-27b if gpt-oss-20b hits 429/TPD
- Clean stop with exact error message if all models exhausted
- Resumes from .triage_checkpoint.csv without reprocessing
"""

import os
import re
import sys
import time
import json
import hashlib
import argparse
import pandas as pd
import numpy as np
from dotenv import load_dotenv
from groq import Groq
import httpx

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_RAW = os.path.join(BASE_DIR, "data", "raw")
DATA_PROCESSED = os.path.join(BASE_DIR, "data", "processed")
os.makedirs(DATA_PROCESSED, exist_ok=True)

MASTER_RAW_PATH = os.path.join(DATA_PROCESSED, "master_raw.csv")
TRIAGED_DATA_PATH = os.path.join(DATA_PROCESSED, "triaged_data.csv")
CHECKPOINT_PATH = os.path.join(DATA_PROCESSED, ".triage_checkpoint.csv")

# Model cascade: primary then fallbacks (separate Groq free-tier quotas)
MODEL_CASCADE = [
    {"id": "openai/gpt-oss-20b", "supports_reasoning_effort": True},
    {"id": "qwen/qwen3.8-27b", "supports_reasoning_effort": True},
]

# Scope exclusion patterns
NON_INDIA_PATTERNS = [
    r"\bdubai\b", r"\buae\b", r"\babu dhabi\b", r"\bsharjah\b", r"\bsingapore\b",
    r"\bsaudi\b", r"\briyadh\b", r"\baustralia\b", r"\bsydney\b", r"\bmelbourne\b",
    r"\bdirham\b", r"\baed\b", r"\bsgd\b", r"\baud\b", r"\bmiddle east\b"
]

INSTAHELP_PATTERNS = [
    r"\binstahelp\b", r"\binsta-help\b", r"\bdaily maid\b", r"\bcooking maid\b",
    r"\bmaid service\b", r"\bdaily cooking\b", r"\bcook\b.*\bmaid\b", r"\b15[- ]minute maid\b"
]

WARRANTY_REFUND_ONLY_PATTERNS = [
    r"\bwarranty claim(ed)?\b", r"\b7-?day warranty\b", r"\b30-?day warranty\b",
    r"\brefund my money\b", r"\brefund pending\b", r"\bgive my refund\b",
    r"\brefund not credited\b", r"\bcheating fraud refund\b"
]

SYS_PROMPT_SINGLE = (
    "You are a Senior Product Management Analyst for Urban Company evaluating customer feedback for repeat booking and retention.\n"
    "Assign a repeat_relevance_score on a scale of 0 to 3 based STRICTLY on these definitions:\n"
    "0 = Generic praise/rant OR pure operational/supply/refund failure (late pro, botched repair, wrong address, refund dispute) "
    "with NO mention of off-app switching, frequency, or post-booking expectations.\n"
    "1 = Completed job went fine/acceptable, but reveals post-booking expectations, subtle friction, or single-category usage ('only use for AC').\n"
    "2 = Mentions need triggers, home-service mindset (planned vs. reactive), frequency, or an off-app alternative "
    "(WhatsApp group, watchman, local vendor, taking pro's number, DIY).\n"
    "3 = Explicitly explains why they booked again, crossed categories, or stopped returning after a completed job.\n\n"
    "Return STRICTLY a JSON object: {\"score\": <0-3>, \"reason\": \"<brief 4-8 word reason>\"}"
)

SYS_PROMPT_BATCH = (
    "You are a Senior Product Management Analyst for Urban Company evaluating customer feedback for repeat booking and retention.\n"
    "Assign a repeat_relevance_score on a scale of 0 to 3 based STRICTLY on these definitions:\n"
    "0 = Generic praise/rant OR pure operational/supply/refund failure (late pro, botched repair, wrong address, refund dispute) "
    "with NO mention of off-app switching, frequency, or post-booking expectations.\n"
    "1 = Completed job went fine/acceptable, but reveals post-booking expectations, subtle friction, or single-category usage ('only use for AC').\n"
    "2 = Mentions need triggers, home-service mindset (planned vs. reactive), frequency, or an off-app alternative "
    "(WhatsApp group, watchman, local vendor, taking pro's number, DIY).\n"
    "3 = Explicitly explains why they booked again, crossed categories, or stopped returning after a completed job.\n\n"
    "You will receive a JSON list of items: [{\"id\": str, \"text\": str}].\n"
    "Return STRICTLY a JSON list: [{\"id\": str, \"score\": int (0-3), \"reason\": str}]"
)

API_TIMEOUT = 30  # seconds - hard timeout on every API call


def log(msg):
    """Print with flush so output is visible in real time."""
    print(msg, flush=True)


def clean_text(text):
    if not isinstance(text, str):
        return ""
    return re.sub(r"\s+", " ", text).strip()


def check_scope_exclusion(text, rating):
    text_lower = text.lower()
    for pat in NON_INDIA_PATTERNS:
        if re.search(pat, text_lower):
            return True, "Non-India geography (UAE/Singapore/Australia/Saudi)"
    for pat in INSTAHELP_PATTERNS:
        if re.search(pat, text_lower):
            return True, "InstaHelp / daily maid cooking (Out of scope)"
    has_refund = any(re.search(pat, text_lower) for pat in WARRANTY_REFUND_ONLY_PATTERNS)
    if has_refund and (rating == 1.0 or rating is None) and len(text.split()) < 35:
        if not re.search(r"\b(again|never|next time|local|offline|whatsapp|switch|habit|often)\b", text_lower):
            return True, "Pure warranty/refund dispute without repeat context"
    return False, None


def merge_and_deduplicate():
    log("=" * 80)
    log("1. MERGING RAW DATASETS & RUNNING SCOPE EXCLUSIONS")
    log("=" * 80)

    raw_configs = [
        ("01_app_reviews.csv", os.path.join(DATA_RAW, "01_app_reviews.csv")),
        ("02_complaint_forums.csv", os.path.join(DATA_RAW, "02_complaint_forums.csv")),
        ("03_reddit_forums.csv", os.path.join(DATA_RAW, "03_reddit_forums.csv")),
        ("04_youtube_social.csv", os.path.join(DATA_RAW, "04_youtube_social.csv")),
    ]

    dfs = []
    for fname, fpath in raw_configs:
        if not os.path.exists(fpath):
            raise FileNotFoundError(f"Missing required raw file: {fpath}")
        df = pd.read_csv(fpath)
        df["origin_file"] = fname
        log(f"Loaded {fname:25s}: {len(df):5d} rows")
        dfs.append(df)

    merged = pd.concat(dfs, ignore_index=True)
    log(f"\nTotal merged raw records: {len(merged)}")

    standardized = []
    for idx, row in merged.iterrows():
        source_id = str(row.get("source_id", f"RAW_{idx}"))
        platform = str(row.get("platform", "Unknown"))
        source_group = str(row.get("source_group", "unknown"))
        community = str(row.get("community_name", "")) if pd.notna(row.get("community_name")) else platform
        rating_raw = row.get("rating", np.nan)
        try:
            rating = float(rating_raw) if pd.notna(rating_raw) else None
        except Exception:
            rating = None

        standardized.append({
            "source_id": source_id,
            "platform": platform,
            "source_group": source_group,
            "community_name": community,
            "rating": rating,
            "post_date": str(row.get("post_date", "2026-11-24")),
            "query_type": str(row.get("query_type", "brand")),
            "bias_flag": str(row.get("bias_flag", "standard")),
            "raw_text": clean_text(row.get("raw_text", "")),
            "url": str(row.get("url", "")),
            "origin_file": row.get("origin_file", "")
        })

    master_df = pd.DataFrame(standardized)

    # Deduplication
    master_df["text_hash"] = master_df["raw_text"].apply(
        lambda t: hashlib.md5(re.sub(r"[^a-zA-Z0-9]", "", t.lower())[:200].encode("utf-8")).hexdigest()
        if len(t) > 0 else ""
    )
    is_dup = master_df.duplicated(subset=["text_hash"], keep="first")
    master_df["is_duplicate"] = is_dup

    excluded_flags = []
    exclusion_reasons = []
    for idx, row in master_df.iterrows():
        if row["is_duplicate"]:
            excluded_flags.append(True)
            exclusion_reasons.append("Duplicate record")
        elif len(row["raw_text"]) < 20:
            excluded_flags.append(True)
            exclusion_reasons.append("Too short / uninformative (< 20 chars)")
        else:
            is_excl, reason = check_scope_exclusion(row["raw_text"], row["rating"])
            excluded_flags.append(is_excl)
            exclusion_reasons.append(reason)

    master_df["is_scope_excluded"] = excluded_flags
    master_df["exclusion_reason"] = exclusion_reasons

    master_df.to_csv(MASTER_RAW_PATH, index=False, encoding="utf-8")
    log(f"\nSaved master raw file to: {MASTER_RAW_PATH}")
    log(f"Total Rows: {len(master_df)}")
    log(f"Duplicates: {is_dup.sum()}")
    log(f"Scope Excluded: {sum(excluded_flags)}")
    log(f"Eligible for Stage-1 Triage: {sum(not f for f in excluded_flags)}")

    return master_df


def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in environment or .env file.")
    # Create client with 30-second timeout
    return Groq(
        api_key=api_key,
        timeout=httpx.Timeout(API_TIMEOUT, connect=10.0)
    )


class ModelManager:
    """Manages model cascade with automatic fallback on rate limits / daily quota."""

    def __init__(self):
        self.current_index = 0
        self.exhausted = set()  # model IDs that hit daily/hard limits

    @property
    def current_model(self):
        return MODEL_CASCADE[self.current_index]

    @property
    def model_id(self):
        return self.current_model["id"]

    def mark_exhausted(self, model_id, reason):
        self.exhausted.add(model_id)
        log(f"\n[MODEL EXHAUSTED] {model_id}: {reason}")
        # Try to advance to next non-exhausted model
        for i, m in enumerate(MODEL_CASCADE):
            if m["id"] not in self.exhausted:
                self.current_index = i
                log(f"[FALLBACK] Switching to {m['id']}")
                return True
        return False  # All models exhausted

    def all_exhausted(self):
        return len(self.exhausted) >= len(MODEL_CASCADE)

    def get_extra_kwargs(self):
        """Return model-specific kwargs like reasoning_effort."""
        if self.current_model.get("supports_reasoning_effort"):
            return {"reasoning_effort": "low"}
        return {}


def is_fatal_rate_limit(error_str):
    """Check if the error indicates a daily/hard quota (TPD) vs transient RPM limit."""
    fatal_keywords = ["daily", "tokens per day", "tpd", "quota exceeded", "resource_exhausted"]
    return any(kw in error_str for kw in fatal_keywords)


def parse_single_response(raw_content):
    """Parse a single {score, reason} JSON from model response."""
    try:
        start = raw_content.find('{')
        end = raw_content.rfind('}')
        if start != -1 and end != -1 and end > start:
            parsed = json.loads(raw_content[start:end + 1])
            score = int(parsed.get("score", 0))
            reason = str(parsed.get("reason", "")).strip()
            return min(max(score, 0), 3), reason
    except Exception:
        pass

    # Regex fallback
    score_match = re.search(r'["\']?score["\']?\s*:\s*([0-3])', raw_content, re.IGNORECASE)
    reason_match = re.search(r'["\']?reason["\']?\s*:\s*["\']([^"\'\n\r]+)["\']', raw_content, re.IGNORECASE)
    if score_match:
        score = int(score_match.group(1))
        reason = reason_match.group(1).strip() if reason_match else "Extracted via regex"
        return min(max(score, 0), 3), reason

    return 0, "No structured score found"


def parse_batch_response(raw_content, batch_items):
    """Parse a [{id, score, reason}] JSON list from model response."""
    results = {}
    try:
        start = raw_content.find('[')
        end = raw_content.rfind(']')
        if start != -1 and end != -1 and end > start:
            parsed_list = json.loads(raw_content[start:end + 1])
            for obj in parsed_list:
                item_id = str(obj.get("id"))
                s = min(max(int(obj.get("score", 0)), 0), 3)
                r = str(obj.get("reason", "")).strip()
                results[item_id] = (s, r)
    except Exception:
        pass

    # Fill in any missing items via regex or default
    for item in batch_items:
        iid = str(item["id"])
        if iid not in results:
            pat = rf'"{re.escape(iid)}"[^}}]*?"score"\s*:\s*([0-3])'
            m = re.search(pat, raw_content, re.IGNORECASE)
            if m:
                results[iid] = (int(m.group(1)), "Batch regex extracted")
            else:
                results[iid] = (0, "Batch fallback default")

    return results


def call_groq_single(client, model_mgr, text, max_retries=3):
    """Call Groq for a single long-form feedback. Auto-fallback on quota errors."""
    for attempt in range(max_retries):
        if model_mgr.all_exhausted():
            return 0, "ALL_MODELS_EXHAUSTED"
        try:
            extra = model_mgr.get_extra_kwargs()
            response = client.chat.completions.create(
                model=model_mgr.model_id,
                messages=[
                    {"role": "system", "content": SYS_PROMPT_SINGLE},
                    {"role": "user", "content": f"Customer Feedback Text:\n\"{text[:2000]}\""}
                ],
                max_tokens=2048,
                temperature=0.0,
                **extra
            )
            return parse_single_response(response.choices[0].message.content.strip())

        except Exception as e:
            err_str = str(e).lower()
            if "rate limit" in err_str or "429" in err_str or "resource_exhausted" in err_str:
                if is_fatal_rate_limit(err_str):
                    if not model_mgr.mark_exhausted(model_mgr.model_id, str(e)[:200]):
                        return 0, "ALL_MODELS_EXHAUSTED"
                    continue  # retry with new model immediately
                else:
                    wait_time = min((2 ** attempt) * 2 + 1, 15)
                    log(f"[429 RPM] Backing off {wait_time}s (attempt {attempt + 1})...")
                    time.sleep(wait_time)
            elif "timeout" in err_str or "timed out" in err_str:
                log(f"[TIMEOUT] Request timed out after {API_TIMEOUT}s (attempt {attempt + 1})")
                time.sleep(1)
            else:
                log(f"[API Error] {str(e)[:120]} (attempt {attempt + 1})")
                time.sleep(1.5)

    return 0, "Max retries exceeded"


def call_groq_batch(client, model_mgr, batch_items, max_retries=3):
    """Call Groq for a batch of short reviews. Auto-fallback on quota errors."""
    for attempt in range(max_retries):
        if model_mgr.all_exhausted():
            return {str(item["id"]): (0, "ALL_MODELS_EXHAUSTED") for item in batch_items}
        try:
            prompt_input = [{"id": item["id"], "text": item["text"][:600]} for item in batch_items]
            extra = model_mgr.get_extra_kwargs()
            response = client.chat.completions.create(
                model=model_mgr.model_id,
                messages=[
                    {"role": "system", "content": SYS_PROMPT_BATCH},
                    {"role": "user", "content": json.dumps(prompt_input)}
                ],
                max_tokens=2048,
                temperature=0.0,
                **extra
            )
            return parse_batch_response(response.choices[0].message.content.strip(), batch_items)

        except Exception as e:
            err_str = str(e).lower()
            if "rate limit" in err_str or "429" in err_str or "resource_exhausted" in err_str:
                if is_fatal_rate_limit(err_str):
                    if not model_mgr.mark_exhausted(model_mgr.model_id, str(e)[:200]):
                        return {str(item["id"]): (0, "ALL_MODELS_EXHAUSTED") for item in batch_items}
                    continue
                else:
                    wait_time = min((2 ** attempt) * 2 + 1, 15)
                    log(f"[429 RPM Batch] Backing off {wait_time}s (attempt {attempt + 1})...")
                    time.sleep(wait_time)
            elif "timeout" in err_str or "timed out" in err_str:
                log(f"[TIMEOUT Batch] Request timed out after {API_TIMEOUT}s (attempt {attempt + 1})")
                time.sleep(1)
            else:
                log(f"[API Error Batch] {str(e)[:120]} (attempt {attempt + 1})")
                time.sleep(1.5)

    return {str(item["id"]): (0, "Batch max retries exceeded") for item in batch_items}


def save_checkpoint(processed_map):
    chk_df = pd.DataFrame([
        {"source_id": k, "repeat_relevance_score": v[0], "relevance_reason": v[1]}
        for k, v in processed_map.items()
    ])
    chk_df.to_csv(CHECKPOINT_PATH, index=False)


def run_triage(df_eligible, sample_size=None):
    client = get_groq_client()
    model_mgr = ModelManager()

    log("\n" + "=" * 80)
    log(f"2. RUNNING FAST STAGE-1 TRIAGE (Primary: {model_mgr.model_id})")
    log(f"   Fallback chain: {' -> '.join(m['id'] for m in MODEL_CASCADE)}")
    log(f"   API timeout: {API_TIMEOUT}s per call")
    log("=" * 80)

    is_sample_run = bool(sample_size and sample_size < len(df_eligible))

    if is_sample_run:
        log(f"Creating stratified test sample of {sample_size} records across source groups...")
        sampled_dfs = []
        groups = df_eligible["source_group"].unique()
        base_per_group = sample_size // len(groups)
        remainder = sample_size % len(groups)
        for i, g in enumerate(groups):
            sub = df_eligible[df_eligible["source_group"] == g]
            n_take = base_per_group + (1 if i < remainder else 0)
            sampled_dfs.append(sub.sample(n=min(len(sub), n_take), random_state=42))
        target_df = pd.concat(sampled_dfs).sample(frac=1.0, random_state=42).head(sample_size).copy()
    else:
        target_df = df_eligible.copy()

    log(f"Total rows to triage: {len(target_df)}")

    # Load checkpoint
    processed_map = {}
    if os.path.exists(CHECKPOINT_PATH) and not is_sample_run:
        chk = pd.read_csv(CHECKPOINT_PATH)
        for _, row in chk.iterrows():
            processed_map[str(row["source_id"])] = (int(row["repeat_relevance_score"]), str(row["relevance_reason"]))
        log(f"Loaded {len(processed_map)} triaged rows from checkpoint. Resuming...")

    # Split into batchable vs single
    batchable_records = []
    single_records = []
    already_done = 0

    for idx, row in target_df.iterrows():
        sid = str(row["source_id"])
        if sid in processed_map:
            already_done += 1
            continue
        if row["source_group"] == "app_store" and len(row["raw_text"]) < 700:
            batchable_records.append({"id": sid, "text": row["raw_text"]})
        else:
            single_records.append(row)

    remaining = len(batchable_records) + len(single_records)
    log(f"Already checkpointed     : {already_done}")
    log(f"Remaining to evaluate    : {remaining}")
    log(f"  Batched (App Store)    : {len(batchable_records)} (chunks of 10)")
    log(f"  Individual (Long-form) : {len(single_records)}")

    if remaining == 0:
        log("All rows already triaged from checkpoint!")
    else:
        start_all = time.time()
        call_count = 0
        all_models_dead = False

        # 1. Process Batched App Store Reviews
        BATCH_CHUNK_SIZE = 10
        for b_idx in range(0, len(batchable_records), BATCH_CHUNK_SIZE):
            if model_mgr.all_exhausted():
                all_models_dead = True
                break

            chunk = batchable_records[b_idx:b_idx + BATCH_CHUNK_SIZE]
            batch_res = call_groq_batch(client, model_mgr, chunk)
            call_count += 1

            for sid, (sc, rsn) in batch_res.items():
                if rsn == "ALL_MODELS_EXHAUSTED":
                    all_models_dead = True
                    break
                processed_map[sid] = (sc, rsn)

            if all_models_dead:
                break

            time.sleep(0.3)

            # Checkpoint every 50 new records
            new_total = len(processed_map)
            if new_total % 50 < BATCH_CHUNK_SIZE and not is_sample_run:
                save_checkpoint(processed_map)

            elapsed = time.time() - start_all
            done_so_far = b_idx + len(chunk)
            log(f"[BATCH] {done_so_far}/{len(batchable_records)} app reviews | Model: {model_mgr.model_id} | {elapsed:.0f}s elapsed | Total triaged: {len(processed_map)}")

        # 2. Process Long Individual Records
        if not all_models_dead:
            for s_idx, row in enumerate(single_records):
                if model_mgr.all_exhausted():
                    all_models_dead = True
                    break

                sid = str(row["source_id"])
                sc, rsn = call_groq_single(client, model_mgr, row["raw_text"])

                if rsn == "ALL_MODELS_EXHAUSTED":
                    all_models_dead = True
                    break

                call_count += 1
                processed_map[sid] = (sc, rsn)
                time.sleep(0.3)

                new_total = len(processed_map)
                if new_total % 50 == 0 and not is_sample_run:
                    save_checkpoint(processed_map)

                if (s_idx + 1) % 5 == 0 or s_idx == len(single_records) - 1:
                    elapsed = time.time() - start_all
                    log(f"[SINGLE] {s_idx + 1}/{len(single_records)} | Score: {sc} | {rsn[:30]} | Model: {model_mgr.model_id} | {elapsed:.0f}s | Total: {len(processed_map)}")

        total_time = time.time() - start_all

        # Final checkpoint save
        if not is_sample_run:
            save_checkpoint(processed_map)

        if all_models_dead:
            log("\n" + "!" * 80)
            log("ALL GROQ MODELS EXHAUSTED (Daily token limit reached on all models).")
            log(f"Triaged so far: {len(processed_map)} / {len(target_df)} rows")
            log(f"Checkpoint saved to: {CHECKPOINT_PATH}")
            log("Re-run this script later (quotas reset daily) with --full to resume.")
            log("!" * 80)

    # Assign scores back
    target_df["repeat_relevance_score"] = [processed_map.get(str(sid), (0, ""))[0] for sid in target_df["source_id"]]
    target_df["relevance_reason"] = [processed_map.get(str(sid), (0, ""))[1] for sid in target_df["source_id"]]

    target_df.to_csv(TRIAGED_DATA_PATH, index=False, encoding="utf-8")
    log(f"\nTriaged data saved to: {TRIAGED_DATA_PATH}")

    print_funnel_table(target_df)

    if is_sample_run and remaining > 0:
        full_eligible = len(df_eligible)
        rate = len(target_df) / total_time if total_time > 0 else 1.0
        est_min = (full_eligible / rate) / 60
        log("\n" + "=" * 80)
        log("SAMPLE RUN ESTIMATION REPORT (OPTIMIZED)")
        log("=" * 80)
        log(f"Sample Size Evaluated   : {len(target_df)} rows")
        log(f"API Calls Made          : {call_count}")
        log(f"Total Time              : {total_time:.1f}s (~{total_time / len(target_df):.2f}s/row)")
        log(f"Full Eligible Dataset   : {full_eligible} rows")
        log(f"Estimated Full Runtime  : {est_min:.1f} minutes")
        log("=" * 80)

    return target_df


def print_funnel_table(df):
    log("\n" + "=" * 80)
    log("STAGE-1 RELEVANCE FUNNEL TABLE")
    log("=" * 80)

    score_counts = df["repeat_relevance_score"].value_counts().sort_index()
    score_desc = {
        0: "0 (Generic praise/rant / Pure operational defect)",
        1: "1 (Completed job / Post-booking friction / Single category)",
        2: "2 (Need trigger / Routine frequency / Off-app alternative)",
        3: "3 (Explicit repeat reason / Cross-category / Stopped returning)"
    }
    log("Relevance Score Distribution:")
    for s in [0, 1, 2, 3]:
        cnt = score_counts.get(s, 0)
        pct = (cnt / len(df)) * 100 if len(df) > 0 else 0
        log(f"  Score {score_desc[s]:65s}: {cnt:4d} ({pct:5.1f}%)")

    log("\nBreakdown by Source Group:")
    sg_table = df.groupby("source_group").agg(
        total=("repeat_relevance_score", "count"),
        avg_score=("repeat_relevance_score", "mean"),
        high_pct=("repeat_relevance_score", lambda x: (x >= 2).mean() * 100)
    ).reset_index()
    log(sg_table.to_string(index=False))

    def bucket_rating(r):
        if pd.isna(r):
            return "Unrated / Forum"
        elif r <= 2.0:
            return "1-2 Star"
        elif r == 3.0:
            return "3 Star"
        else:
            return "4-5 Star"

    df = df.copy()
    df["rating_bucket"] = df["rating"].apply(bucket_rating)
    log("\nBreakdown by Rating Bucket:")
    rb_table = df.groupby("rating_bucket").agg(
        total=("repeat_relevance_score", "count"),
        avg_score=("repeat_relevance_score", "mean"),
        high_pct=("repeat_relevance_score", lambda x: (x >= 2).mean() * 100)
    ).reset_index()
    log(rb_table.to_string(index=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=30, help="Stratified sample size (default: 30). Use 0 for full.")
    parser.add_argument("--full", action="store_true", help="Run on full eligible dataset.")
    args = parser.parse_args()

    master_df = merge_and_deduplicate()
    eligible_df = master_df[~master_df["is_scope_excluded"]].copy()

    sample_size = None if args.full or args.sample == 0 else args.sample
    triaged = run_triage(eligible_df, sample_size=sample_size)

    log("\n" + "=" * 80)
    log("SAMPLE EVALUATED ROWS (First 5)")
    log("=" * 80)
    for i, (_, row) in enumerate(triaged.head(5).iterrows()):
        log(f"[{i + 1}] ID: {row['source_id']} | Source: {row['source_group']} | Rating: {row['rating']}")
        log(f"    Score: {row['repeat_relevance_score']} / 3 | Reason: {row['relevance_reason']}")
        log(f"    Text : \"{row['raw_text'][:130]}...\"\n")


if __name__ == "__main__":
    main()
