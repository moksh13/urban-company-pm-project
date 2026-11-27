#!/usr/bin/env python3
"""
Step 9 Polish & Step 10A Preparation (Pure Python, Zero New LLM Calls)
Script: 01_discovery_engine/scripts/08b_polish_matrix_and_golden_prep.py

Outputs:
1. 01_discovery_engine/outputs/repeater_benchmarks.csv
2. 01_discovery_engine/outputs/opportunity_comparison_matrix.csv (Non-repeaters rolled up to crisp themes)
3. 01_discovery_engine/outputs/golden_set_25.csv (25 stratified rows with blank Human_* columns)
4. 01_discovery_engine/outputs/disconfirming_evidence.csv (2-3 counter-examples per top 5 actionable themes)
"""

import os
import pandas as pd
import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PROCESSED = os.path.join(BASE_DIR, "data", "processed")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
os.makedirs(OUTPUTS_DIR, exist_ok=True)

BEHAVIORAL_PATH = os.path.join(DATA_PROCESSED, "behavioral_signals.csv")
INVESTOR_PATH = os.path.join(DATA_PROCESSED, "investor_ground_truth.csv")


def normalize_mechanism(m):
    m_str = str(m).strip().replace(" ", "_")
    if "Positive_Repeat" in m_str:
        return "Positive_Repeat_Habit"
    return m_str


def map_opportunity_theme(row):
    """Maps non-repeater rows to crisp, actionable PM opportunity themes."""
    mech = row["churn_mechanism_norm"]
    alt = str(row.get("off_app_alternative", "None_Mentioned"))
    cat = str(row.get("service_category", ""))

    if mech == "Category_Blindness":
        if "Salon" in cat or "Cleaning" in cat:
            return "Single-Category Silo & Package Rigidity (Salon / Cleaning)"
        return "Cross-Category Unawareness After Core Anchor Booking"
    elif mech == "PostService_Dropoff":
        return "Post-Service Dormancy & Forgotten Maintenance Cadence (Day 30-90)"
    elif mech == "Disintermediation":
        if alt == "Direct_UC_Pro_Bypass":
            return "Direct Technician Disintermediation (Saving Pro Personal Number)"
        return "Hyperlocal Society/Watchman & Known-Vendor Fallback"
    elif mech == "Upsell_Trust_Erosion":
        return "Unexplained Diagnosis & High-Ticket Upsell Anxiety (AC / Appliance)"
    elif mech == "Price_Mental_Anchor":
        if alt in ["Maid_Househelp", "Society_WhatsApp_MyGate", "Local_Known_Vendor", "DIY"]:
            return "Price Anchoring vs. Informal Domestic Help / Watchman Rates"
        return "Platform Fee & Recurring Price Escalation Friction"
    else:
        return f"Other Behavioral Friction ({mech})"


def build_repeater_benchmarks(df_rep):
    bench = df_rep.groupby(["service_category", "home_service_mindset"]).agg(
        repeater_count=("source_id", "count"),
        dominant_cohort=("customer_cohort", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "Single_Category_Repeater"),
        dominant_discovery=("first_discovery_channel", lambda x: x.mode().iloc[0] if len(x.mode()) > 0 else "Unknown"),
        solvable_pct=("solvable_customer_side_only", lambda x: round(x.astype(bool).mean() * 100, 1)),
        representative_quote=("verbatim_quote", "first"),
        sample_url=("url", "first")
    ).reset_index().sort_values(by="repeater_count", ascending=False)

    bench["share_of_repeaters_pct"] = (bench["repeater_count"] / len(df_rep) * 100).round(1)
    out_path = os.path.join(OUTPUTS_DIR, "repeater_benchmarks.csv")
    bench.to_csv(out_path, index=False, encoding="utf-8")
    print(f"Saved {out_path} ({len(bench)} repeater benchmark segments from {len(df_rep)} rows)")
    return bench


def build_opportunity_matrix(df_non_rep):
    df = df_non_rep.copy()
    df["Opportunity_Theme"] = df.apply(map_opportunity_theme, axis=1)

    # Compute source weights so complaint_forum <= 15% and 1-2* app_store <= 25%
    is_comp = df["source_group"] == "complaint_forum"
    is_low_app = (df["source_group"] == "app_store") & (df["rating"].isin([1.0, 2.0]))
    comp_share = is_comp.mean()
    low_share = is_low_app.mean()

    def row_weight(r):
        if r["source_group"] == "complaint_forum" and comp_share > 0.15:
            return 0.15 / comp_share
        if r["source_group"] == "app_store" and r["rating"] in [1.0, 2.0] and low_share > 0.25:
            return 0.25 / low_share
        return 1.0

    df["bias_weight"] = df.apply(row_weight, axis=1)

    rows = []
    for theme, grp in df.groupby("Opportunity_Theme"):
        ev_count = len(grp)
        spread = grp["source_group"].nunique()
        top_cats = ", ".join(grp["service_category"].value_counts().head(2).index.tolist())
        nww_pct = round(grp["nothing_went_wrong_churn_signal"].astype(bool).mean() * 100, 1)
        solv_pct = round(grp["solvable_customer_side_only"].astype(bool).mean() * 100, 1)

        # Top non-None off-app alternative if present
        non_none_alts = grp[grp["off_app_alternative"] != "None_Mentioned"]["off_app_alternative"]
        top_alt = non_none_alts.mode().iloc[0] if len(non_none_alts) > 0 else "None_Mentioned"

        weighted_ev = grp["bias_weight"].sum()
        # Composite score normalized 0-100
        raw_score = weighted_ev * (0.35 + 0.35 * (nww_pct / 100) + 0.30 * (solv_pct / 100)) * (1 + 0.1 * (spread - 1))
        status = "Actionable" if solv_pct >= 50.0 else "Quarantined_Constraint_Risk"

        rows.append({
            "Opportunity_Theme": theme,
            "Evidence_Count": ev_count,
            "Cross_Source_Spread": f"{spread}/4 sources",
            "Top_Affected_Categories": top_cats,
            "Nothing_Went_Wrong_Pct": nww_pct,
            "Solvable_Customer_Side_Pct": solv_pct,
            "Top_Off_App_Alternative": top_alt,
            "_raw_score": raw_score,
            "Constraint_Status": status
        })

    matrix = pd.DataFrame(rows)
    max_raw = matrix["_raw_score"].max() if len(matrix) > 0 else 1.0
    matrix["Bias_Adjusted_Score_100"] = (matrix["_raw_score"] / max_raw * 100).round(1)
    matrix = matrix.drop(columns=["_raw_score"]).sort_values(
        by=["Constraint_Status", "Bias_Adjusted_Score_100"], ascending=[True, False]
    ).reset_index(drop=True)
    # Sort strictly by Bias_Adjusted_Score_100 descending
    matrix = matrix.sort_values(by="Bias_Adjusted_Score_100", ascending=False).reset_index(drop=True)
    matrix.insert(0, "Rank", range(1, len(matrix) + 1))

    out_path = os.path.join(OUTPUTS_DIR, "opportunity_comparison_matrix.csv")
    matrix.to_csv(out_path, index=False, encoding="utf-8")
    print(f"Saved {out_path} ({len(matrix)} crisp themes from {len(df)} non-repeater rows)")
    return matrix


def build_golden_set_25(df):
    """Create 25 stratified rows with blank Human_* columns for manual labeling."""
    def bucket(r):
        if pd.isna(r):
            return "Unrated"
        elif r <= 2.0:
            return "1-2*"
        elif r == 3.0:
            return "3*"
        return "4-5*"

    df = df.copy()
    df["rb"] = df["rating"].apply(bucket)

    # Target stratified quotas totaling 25 rows
    strata = [
        (df[(df["source_group"] == "app_store") & (df["rb"] == "1-2*")], 2),
        (df[(df["source_group"] == "app_store") & (df["rb"] == "3*")], 3),
        (df[(df["source_group"] == "app_store") & (df["rb"] == "4-5*")], 5),
        (df[df["source_group"] == "complaint_forum"], 3),
        (df[(df["source_group"] == "community_forum") & (df["query_type"] == "brand")], 4),
        (df[(df["source_group"] == "community_forum") & (df["query_type"] == "non_brand")], 4),
        (df[df["source_group"] == "youtube_social"], 4),
    ]

    picked = []
    for sub, n in strata:
        if len(sub) > 0:
            picked.append(sub.sample(n=min(len(sub), n), random_state=42))

    golden = pd.concat(picked).drop_duplicates(subset=["source_id"]).head(25).copy()

    out = pd.DataFrame({
        "source_id": golden["source_id"],
        "platform": golden["platform"],
        "rating": golden["rating"],
        "query_type": golden["query_type"],
        "raw_text": golden["raw_text"],
        "url": golden["url"],
        "AI_customer_cohort": golden["customer_cohort"],
        "AI_churn_mechanism": golden["churn_mechanism_norm"],
        "AI_off_app_alternative": golden["off_app_alternative"],
        "AI_nothing_went_wrong_churn_signal": golden["nothing_went_wrong_churn_signal"],
        "AI_solvable_customer_side_only": golden["solvable_customer_side_only"],
        "Human_customer_cohort": "",
        "Human_churn_mechanism": "",
        "Human_off_app_alternative": "",
        "Human_nothing_went_wrong_churn_signal": "",
        "Human_solvable_customer_side_only": "",
        "Where_AI_Failed_Notes": ""
    })

    out_path = os.path.join(OUTPUTS_DIR, "golden_set_25.csv")
    out.to_csv(out_path, index=False, encoding="utf-8")
    print(f"Saved {out_path} ({len(out)} stratified rows for hand-labeling)")
    return out


def build_disconfirming_evidence(df_beh, matrix):
    """Pull 2-3 real counter-examples per top Actionable theme from behavioral_signals & investor_ground_truth."""
    df_inv = pd.read_csv(INVESTOR_PATH) if os.path.exists(INVESTOR_PATH) else pd.DataFrame()
    df_rep = df_beh[df_beh["churn_mechanism_norm"] == "Positive_Repeat_Habit"]

    actionable = matrix[matrix["Constraint_Status"] == "Actionable"].head(5)
    # If fewer than 5 strictly Actionable, take top 5 overall so we have 5 themes covered
    if len(actionable) < 5:
        actionable = matrix.head(5)

    counter_rows = []
    for _, t_row in actionable.iterrows():
        theme = t_row["Opportunity_Theme"]
        top_cat = t_row["Top_Affected_Categories"].split(",")[0].strip()

        # 1. Counter-example from satisfied repeaters in same category
        cat_reps = df_rep[df_rep["service_category"] == top_cat]
        if len(cat_reps) == 0:
            cat_reps = df_rep
        for _, r in cat_reps.head(2).iterrows():
            counter_rows.append({
                "Opportunity_Theme": theme,
                "Counter_Evidence_Source": f"Customer Repeater ({r['platform']} | {r['service_category']})",
                "Counter_Signal_Type": "Within-Category Positive Repeater",
                "Counter_Excerpt": r["verbatim_quote"],
                "Implication_For_PM": "Shows that barrier is not universal; segmenting triggers separates repeaters from drop-offs.",
                "URL": r["url"]
            })

        # 2. Counter-example from Investor Ground Truth
        if len(df_inv) > 0:
            inv_match = df_inv[df_inv["topic_tag"].str.contains("repeat|retention|cross", case=False, na=False)]
            inv_sample = inv_match.sample(n=1, random_state=len(counter_rows)) if len(inv_match) > 0 else df_inv.head(1)
            for _, ir in inv_sample.iterrows():
                counter_rows.append({
                    "Opportunity_Theme": theme,
                    "Counter_Evidence_Source": f"Investor Ground Truth ({ir['quarter']} | {ir['document_name']} p.{ir['page_number']})",
                    "Counter_Signal_Type": "Macro Retention Benchmark",
                    "Counter_Excerpt": str(ir["exact_excerpt"])[:320],
                    "Implication_For_PM": "Macro ~84% repeat NTV proves high repeat among retained cohorts; opportunity is converting silent 1-timers.",
                    "URL": "https://investorrelations.urbancompany.com/financials"
                })

    df_counter = pd.DataFrame(counter_rows)
    out_path = os.path.join(OUTPUTS_DIR, "disconfirming_evidence.csv")
    df_counter.to_csv(out_path, index=False, encoding="utf-8")
    print(f"Saved {out_path} ({len(df_counter)} counter-examples across {len(actionable)} themes)")
    return df_counter


def main():
    df_beh = pd.read_csv(BEHAVIORAL_PATH)
    df_beh["churn_mechanism_norm"] = df_beh["churn_mechanism"].apply(normalize_mechanism)

    df_rep = df_beh[df_beh["churn_mechanism_norm"] == "Positive_Repeat_Habit"].copy()
    df_non_rep = df_beh[df_beh["churn_mechanism_norm"] != "Positive_Repeat_Habit"].copy()

    print("=" * 80)
    print("STEP 9 POLISH & STEP 10A GOLDEN SET PREPARATION")
    print("=" * 80)
    print(f"Total behavioral_signals.csv: {len(df_beh)} (Repeaters: {len(df_rep)} | Non-Repeaters: {len(df_non_rep)})")

    build_repeater_benchmarks(df_rep)
    matrix = build_opportunity_matrix(df_non_rep)
    build_golden_set_25(df_beh)
    build_disconfirming_evidence(df_beh, matrix)

    print("\n" + "=" * 80)
    print("CLEANED OPPORTUNITY COMPARISON MATRIX (TOP 8 THEMES)")
    print("=" * 80)
    cols = ["Rank", "Opportunity_Theme", "Evidence_Count", "Cross_Source_Spread", "Nothing_Went_Wrong_Pct", "Solvable_Customer_Side_Pct", "Bias_Adjusted_Score_100", "Constraint_Status"]
    print(matrix[cols].head(8).to_string(index=False))


if __name__ == "__main__":
    main()
