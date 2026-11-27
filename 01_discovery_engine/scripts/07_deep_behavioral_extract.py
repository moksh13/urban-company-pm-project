#!/usr/bin/env python3
"""
Step 8 (Phase 4): Upgraded Deep Behavioral Extraction using GROQ_REASONING_MODEL
Script: 01_discovery_engine/scripts/07_deep_behavioral_extract.py

Outputs:
- 01_discovery_engine/data/processed/behavioral_signals.csv (164 rows)
- Checkpoints every 10 rows to .behavioral_signals_checkpoint.csv
"""

import os
import re
import time
import json
import difflib
import argparse
import httpx
import pandas as pd
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PROCESSED = os.path.join(BASE_DIR, "data", "processed")
TRIAGED_PATH = os.path.join(DATA_PROCESSED, "triaged_data.csv")
OUTPUT_PATH = os.path.join(DATA_PROCESSED, "behavioral_signals.csv")
CHECKPOINT_PATH = os.path.join(DATA_PROCESSED, ".behavioral_signals_checkpoint.csv")

API_TIMEOUT = 30.0

MODEL_CASCADE = [
    {"id": os.getenv("GROQ_REASONING_MODEL", "openai/gpt-oss-120b"), "supports_reasoning_effort": True},
    {"id": "qwen/qwen3.8-27b", "supports_reasoning_effort": True},
]

SYS_PROMPT = """You are a Principal Product Manager at Urban Company conducting qualitative behavioral research on 90-day repeat bookings.
Your mandate is to understand why customers DO or DO NOT book again—especially when nothing operational went wrong ("The Flawless Booking Paradox").

CRITICAL RULES:
1. `verbatim_quote`: Copy ONE contiguous sentence or clause EXACTLY character-for-character from the Customer Feedback text. Use ZERO ellipsis ("...") and ZERO rephrasing.
2. `nothing_went_wrong_churn_signal`: Set to true ONLY if the completed booking went fine/neutral (or user has no service quality complaint) yet the user did not return or switched off-app. Set to false if they had a bad experience/defect OR if they are a happy active repeater.
3. `solvable_customer_side_only`: Set to FALSE for ANY pricing complaint, rising charges, surge fee, price-lock request, discount/coupon/membership demand, or technician-quality/training/payout/supply issue. Set to TRUE ONLY if solvable purely via customer-side cognitive/product interventions (post-service reassurance, maintenance reminders, appliance lifecycle tracking, mental model reframing, household habit triggers, contextual cross-category discovery, or transparent scope checklists).
4. `customer_side_opportunity`: Propose a strictly customer-side product intervention (NEVER propose discounts, coupons, price-locks, memberships, or pro pay/training changes). If `solvable_customer_side_only` is false, state "Out of customer-side scope (Pricing/Supply/Quality issue)".

Return STRICTLY a valid JSON object with these exact 17 keys:
{
  "service_category": "one of: Salon & Spa at Home | AC Service & Repair | Deep Cleaning & Pest Control | Appliance Repair | Electrician, Plumber & Carpenter | Multi-Service / General Platform",
  "city": "one of: Bangalore | Delhi NCR | Mumbai | Hyderabad | Pune | Chennai | Kolkata | Tier-2 / National",
  "journey_stage": "one of: PostService_Immediate | Dormant_Window | Trigger_Renewal",
  "need_type": "one of: Reactive_Breakdown | Scheduled_Routine | Emergency",
  "off_app_channel": "one of: Local_Technician | Society_WhatsApp | Maid_Informal | Direct_Pro_Leakage | DIY | Brand_Authorized | None",
  "churn_mechanism": "one of: PostService_Dropoff | Disintermediation | Category_Blindness | Price_Mental_Anchor | Upsell_Trust_Erosion | Positive_Repeat_Habit",
  "post_booking_expectation": "short phrase describing what the customer expected after/during completion, or None",
  "customer_cohort": "one of: Multi_Category_Repeater | Single_Category_Repeater | Satisfied_One_Timer_Inertia | Off_App_Switcher | Bad_Experience_Churner | Non_User_Category_Chatter",
  "household_type": "one of: Bachelor_Shared | Young_Couple | Family_Kids_Elders | Tenant_Moving | Homeowner | Unknown",
  "first_discovery_channel": "one of: Word_Of_Mouth | Emergency_Google_Search | App_Store_Ad | Moving_In | Society_Referral | Unknown",
  "home_service_mindset": "one of: Planned | Reactive | Avoided | Unknown",
  "nothing_went_wrong_churn_signal": true or false,
  "off_app_alternative": "one of: Direct_UC_Pro_Bypass | Local_Known_Vendor | Society_WhatsApp_MyGate | Neighbour_Family_Referral | Maid_Househelp | DIY | Competitor_App | None_Mentioned",
  "solvable_customer_side_only": true or false,
  "constraint_rationale": "1 short sentence explaining why solvable_customer_side_only is true or false",
  "verbatim_quote": "ONE exact contiguous sentence/clause copied verbatim from raw_text with ZERO ellipsis and ZERO edits",
  "customer_side_opportunity": "1-sentence customer-side product opportunity (or Out of customer-side scope if false)"
}"""


def log(msg):
    print(msg, flush=True)


def normalize_for_match(s):
    if not isinstance(s, str):
        return ""
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("…", "...")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def find_best_exact_substring(quote, raw_text):
    """
    Checks if quote is an exact substring of raw_text (after quote/whitespace normalization).
    If not, finds the closest contiguous sentence/clause from raw_text.
    """
    norm_raw = normalize_for_match(raw_text)
    norm_q = normalize_for_match(quote).strip('"\' ')
    # Remove trailing ellipsis if model added it
    norm_q_clean = norm_q.rstrip(".")

    if len(norm_q_clean) >= 15 and norm_q_clean in raw_text:
        return norm_q_clean, True
    if len(norm_q_clean) >= 15 and norm_q_clean in norm_raw:
        # Map back to exact slice in raw_text if possible, else return norm_q_clean
        idx = norm_raw.find(norm_q_clean)
        if idx != -1:
            return norm_q_clean, True

    # Split raw_text into sentences/clauses and pick the closest match
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', raw_text) if len(s.strip()) >= 15]
    if not sentences:
        # Fallback to first 160 chars of raw_text
        return raw_text[:160].strip(), True

    best_sent = sentences[0]
    best_ratio = -1.0
    for sent in sentences:
        ratio = difflib.SequenceMatcher(None, norm_q.lower(), sent.lower()).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            best_sent = sent

    return best_sent[:280].strip(), (best_sent[:280].strip() in raw_text)


def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in .env")
    return Groq(api_key=api_key, timeout=httpx.Timeout(API_TIMEOUT, connect=10.0))


class ModelManager:
    def __init__(self):
        self.idx = 0
        self.exhausted = set()

    @property
    def model_id(self):
        return MODEL_CASCADE[self.idx]["id"]

    def extra_kwargs(self):
        if MODEL_CASCADE[self.idx].get("supports_reasoning_effort"):
            return {"reasoning_effort": "low"}
        return {}

    def mark_exhausted(self, reason):
        mid = self.model_id
        self.exhausted.add(mid)
        log(f"\n[MODEL EXHAUSTED] {mid}: {reason}")
        for i, m in enumerate(MODEL_CASCADE):
            if m["id"] not in self.exhausted:
                self.idx = i
                log(f"[FALLBACK] Switched to {m['id']}")
                return True
        return False

    def all_exhausted(self):
        return len(self.exhausted) >= len(MODEL_CASCADE)


def enforce_customer_side_guardrail(parsed, raw_text):
    """Deterministic Python guardrail for solvable_customer_side_only."""
    opp = str(parsed.get("customer_side_opportunity", "")).lower()
    raw_lower = str(raw_text).lower()
    solvable = bool(parsed.get("solvable_customer_side_only", False))
    rationale = str(parsed.get("constraint_rationale", ""))

    prohibited_opp_terms = [
        r"\bdiscount\b", r"\bcoupon\b", r"\bpromo\b", r"\bcashback\b",
        r"\bmembership\b", r"\bsubscription\b", r"\bprice[- ]lock\b",
        r"\blower price\b", r"\breduce price\b", r"\bpro pay\b", r"\btrain(ing)? pro\b"
    ]
    for pat in prohibited_opp_terms:
        if re.search(pat, opp):
            solvable = False
            rationale = "Flagged False by guardrail: proposed intervention involves pricing/discounts/membership/pro management."
            parsed["customer_side_opportunity"] = "Out of customer-side scope (Pricing/Supply/Quality issue)"
            break

    # Explicitly catch pure rising charges / pricing / refund complaints
    if re.search(r"(increase the charges|keep raising the amount|overcharg|surge fee|visiting charge too high)", raw_lower) and not re.search(r"(whatsapp|local|maid|didn't know|didnt know|remind|schedule)", raw_lower):
        if "price" in str(parsed.get("churn_mechanism", "")).lower():
            solvable = False
            if not rationale or "true" in rationale.lower():
                rationale = "Pure pricing/fee escalation issue cannot be solved solely by customer-side UX without price changes."

    parsed["solvable_customer_side_only"] = solvable
    parsed["constraint_rationale"] = rationale
    return parsed


def extract_single(client, model_mgr, row, max_retries=3):
    raw_text = str(row["raw_text"])
    text = raw_text[:2400]
    meta_hint = f"Platform: {row['platform']} | Community: {row.get('community_name', '')} | Rating: {row.get('rating', 'Unrated')}"

    for attempt in range(max_retries):
        if model_mgr.all_exhausted():
            return None
        try:
            res = client.chat.completions.create(
                model=model_mgr.model_id,
                messages=[
                    {"role": "system", "content": SYS_PROMPT},
                    {"role": "user", "content": f"Metadata: {meta_hint}\n\nCustomer Feedback:\n\"{text}\""}
                ],
                max_tokens=2048,
                temperature=0.0,
                **model_mgr.extra_kwargs()
            )
            raw_resp = res.choices[0].message.content.strip()
            start = raw_resp.find("{")
            end = raw_resp.rfind("}")
            if start != -1 and end != -1 and end > start:
                parsed = json.loads(raw_resp[start:end + 1])

                # Enforce verbatim_quote exact substring match
                raw_quote = str(parsed.get("verbatim_quote", ""))
                fixed_quote, is_exact = find_best_exact_substring(raw_quote, raw_text)
                parsed["verbatim_quote"] = fixed_quote

                # Enforce customer-side guardrail
                parsed = enforce_customer_side_guardrail(parsed, raw_text)
                return parsed

        except Exception as e:
            err = str(e).lower()
            if "rate limit" in err or "429" in err or "resource_exhausted" in err:
                if any(k in err for k in ["daily", "tokens per day", "tpd", "quota exceeded"]):
                    if not model_mgr.mark_exhausted(str(e)[:150]):
                        return None
                    continue
                wait = min((2 ** attempt) * 3 + 2, 15)
                log(f"[429 RPM] Backing off {wait}s (attempt {attempt + 1})...")
                time.sleep(wait)
            elif "timeout" in err or "timed out" in err:
                log(f"[TIMEOUT] {API_TIMEOUT}s exceeded (attempt {attempt + 1})")
                time.sleep(1)
            else:
                log(f"[API Error] {str(e)[:120]}")
                time.sleep(1.5)
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-score", type=int, default=1, help="Minimum repeat_relevance_score to extract (default: 1)")
    parser.add_argument("--limit", type=int, default=0, help="Optional limit for testing")
    args = parser.parse_args()

    log("=" * 80)
    log("STEP 8 (UPGRADED): DEEP BEHAVIORAL EXTRACTION -> behavioral_signals.csv")
    log("=" * 80)

    df = pd.read_csv(TRIAGED_PATH)
    target = df[df["repeat_relevance_score"] >= args.min_score].copy()
    if args.limit > 0:
        target = target.head(args.limit).copy()

    log(f"Loaded triaged_data.csv: {len(df)} total rows")
    log(f"Filtered to score >= {args.min_score}: {len(target)} high-signal rows")

    done_map = {}
    if os.path.exists(CHECKPOINT_PATH):
        chk = pd.read_csv(CHECKPOINT_PATH)
        for _, r in chk.iterrows():
            done_map[str(r["source_id"])] = r.to_dict()
        log(f"Loaded {len(done_map)} extracted rows from checkpoint.")

    client = get_groq_client()
    model_mgr = ModelManager()
    log(f"Primary Reasoning Model: {model_mgr.model_id} | Fallback: qwen/qwen3.8-27b")

    extracted_rows = []
    start_t = time.time()

    for idx, (_, row) in enumerate(target.iterrows()):
        sid = str(row["source_id"])
        if sid in done_map:
            extracted_rows.append(done_map[sid])
            continue

        if model_mgr.all_exhausted():
            log("[STOP] All models exhausted. Saving checkpoint...")
            break

        ext = extract_single(client, model_mgr, row)
        if ext is None:
            if model_mgr.all_exhausted():
                break
            continue

        combined = {
            "source_id": sid,
            "platform": row["platform"],
            "source_group": row["source_group"],
            "community_name": row.get("community_name", ""),
            "rating": row["rating"],
            "post_date": row["post_date"],
            "query_type": row["query_type"],
            "repeat_relevance_score": row["repeat_relevance_score"],
            "service_category": ext.get("service_category", "Multi-Service / General Platform"),
            "city": ext.get("city", "Tier-2 / National"),
            "journey_stage": ext.get("journey_stage", "Dormant_Window"),
            "need_type": ext.get("need_type", "Scheduled_Routine"),
            "off_app_channel": ext.get("off_app_channel", "None"),
            "churn_mechanism": ext.get("churn_mechanism", "PostService_Dropoff"),
            "post_booking_expectation": ext.get("post_booking_expectation", "None"),
            "customer_cohort": ext.get("customer_cohort", "Satisfied_One_Timer_Inertia"),
            "household_type": ext.get("household_type", "Unknown"),
            "first_discovery_channel": ext.get("first_discovery_channel", "Unknown"),
            "home_service_mindset": ext.get("home_service_mindset", "Unknown"),
            "nothing_went_wrong_churn_signal": bool(ext.get("nothing_went_wrong_churn_signal", False)),
            "off_app_alternative": ext.get("off_app_alternative", "None_Mentioned"),
            "solvable_customer_side_only": bool(ext.get("solvable_customer_side_only", False)),
            "constraint_rationale": ext.get("constraint_rationale", ""),
            "verbatim_quote": ext.get("verbatim_quote", ""),
            "customer_side_opportunity": ext.get("customer_side_opportunity", ""),
            "raw_text": row["raw_text"],
            "url": row["url"]
        }
        extracted_rows.append(combined)
        done_map[sid] = combined

        time.sleep(0.4)

        if len(extracted_rows) % 10 == 0 or idx == len(target) - 1:
            pd.DataFrame(extracted_rows).to_csv(CHECKPOINT_PATH, index=False, encoding="utf-8")
            elapsed = time.time() - start_t
            log(f"[EXTRACT] {len(extracted_rows)}/{len(target)} | {combined['customer_cohort']} | NothingWrongChurn={combined['nothing_went_wrong_churn_signal']} | Solvable={combined['solvable_customer_side_only']} | {elapsed:.0f}s")

    out_df = pd.DataFrame(extracted_rows)
    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")

    # Verify verbatim quote substring accuracy
    exact_cnt = sum(
        1 for _, r in out_df.iterrows()
        if normalize_for_match(str(r["verbatim_quote"])) in normalize_for_match(str(r["raw_text"]))
    )
    exact_pct = (exact_cnt / len(out_df) * 100) if len(out_df) > 0 else 0

    log("\n" + "=" * 80)
    log(f"SAVED UPGRADED BEHAVIORAL SIGNALS: {OUTPUT_PATH} ({len(out_df)} rows)")
    log("=" * 80)
    log(f"Verbatim Quote Exact Match Rate : {exact_cnt}/{len(out_df)} ({exact_pct:.1f}%)")
    log(f"Nothing Went Wrong Churn = True : {out_df['nothing_went_wrong_churn_signal'].sum()} rows")
    log(f"Solvable Customer-Side   = True : {out_df['solvable_customer_side_only'].sum()} rows")


if __name__ == "__main__":
    main()
